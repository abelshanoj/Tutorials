from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Index, func, LargeBinary, text
from sqlalchemy.orm import declarative_base, sessionmaker
from typing import List
from datetime import datetime, timezone
import json
import numpy as np
from services.embedding import embedding_service
import sqlite_vec
from sqlalchemy import event
from sqlalchemy.pool import Pool
from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

genai_client = genai.Client()

@event.listens_for(Pool, "connect")
def load_sqlite_vec(dbapi_connection, connection_record):
    dbapi_connection.enable_load_extension(True)
    sqlite_vec.load(dbapi_connection)
    dbapi_connection.enable_load_extension(False)

engine = create_engine('sqlite:///database.db')
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_note_id = Column(Integer, nullable=False)
    user_id = Column(String, nullable=False, index=True)
    title = Column(String, nullable=True)
    content = Column(Text, nullable=False)
    category = Column(String, nullable=True)
    tags = Column(String, nullable=True)
    embedding = Column(Text, nullable=True)
    embedding_vec = Column(LargeBinary, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index('ix_notes_user_user_note', 'user_id', 'user_note_id', unique=True),
    )



Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class NoteRepository:

    @staticmethod
    def get_notes_by_user(user_id: str) -> List[Note]:
        db = SessionLocal()
        try:
            return db.query(Note).filter(
                Note.user_id == user_id
            ).order_by(Note.user_note_id.asc()).all()
        finally:
            db.close()
    @staticmethod
    def categorize_note(content: str, title: str = "") -> dict:
        prompt = f"""
        Analyze this note and return JSON only, no markdown, no backticks:
        {{
            "category": "One main category (Science, Technology, Personal, Health, Work, Finance, Education, Other)",
            "tags": ["tag1", "tag2", "tag3"]
        }}
        Note Title: {title}
        Note Content: {content}
        """
        try:
            response = genai_client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )
            # Strip markdown fences if present
            raw = response.text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            result = json.loads(raw)
            return {
                "category": result.get("category", "General"),
                "tags": ",".join(result.get("tags", []))
            }
        except (json.JSONDecodeError, Exception) as e:
            # Fallback so note saving never fails due to categorization
            print(f"Categorization failed: {e}")
            return {"category": "General", "tags": ""}
    
    @staticmethod
    def create_note(user_id: str, content: str, title: str) -> Note:
        db = SessionLocal()
        try:
            categorization = NoteRepository.categorize_note(content, title)
            embedding = embedding_service.generate_note_embedding(title, content)
            embedding_vec = np.array(embedding, dtype=np.float32).tobytes()

            max_id = db.query(func.max(Note.user_note_id)).filter(
                Note.user_id == user_id
            ).scalar()
            user_note_id = (max_id or 0) + 1

            note = Note(
                user_id=user_id,
                user_note_id=user_note_id,
                title=title,
                content=content,
                category=categorization["category"],
                tags=categorization["tags"],
                embedding=json.dumps(embedding),
                embedding_vec=embedding_vec
            )
            db.add(note)
            db.commit()
            db.refresh(note)
            return note
        finally:
            db.close()

    @staticmethod
    def semantic_search(user_id: str, query: str, limit: int = 5):
        db = SessionLocal()
        try:
            query_embedding = embedding_service.generate_embedding(query)
            query_bytes = np.array(query_embedding, dtype=np.float32).tobytes()

            results = db.execute(text("""
                SELECT
                    n.*,
                    vec_distance_cosine(n.embedding_vec, :query_vec) as distance
                FROM notes n
                WHERE n.user_id = :user_id
                    AND n.embedding_vec IS NOT NULL
                ORDER BY distance ASC
                LIMIT :limit
            """), {
                "query_vec": query_bytes,
                "user_id": user_id,
                "limit": limit
            }).fetchall()

            notes = []
            for row in results:
                note = Note(
                    id=row.id,
                    user_note_id=row.user_note_id,
                    user_id=row.user_id,
                    title=row.title,
                    content=row.content,
                    category=row.category,
                    tags=row.tags,
                    created_at=row.created_at
                )
                note.similarity = round(1.0 - row.distance, 4)
                notes.append(note)

            return notes
        finally:
            db.close()