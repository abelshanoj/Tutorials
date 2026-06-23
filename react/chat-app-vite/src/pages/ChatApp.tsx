import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate, Link } from 'react-router';
import { useAuth } from '../context/AuthContext';
import { roomApi } from '../api/room';
import type { RoomValue } from '../api/room';
import { messageApi } from '../api/message';
import type { MessageValue } from '../api/message';
import { authApi } from '../api/auth';
import {
  LogOut, Plus, Hash, User, Send, MessagesSquare,
  X, Info
} from 'lucide-react';
import './ChatApp.css';

export default function ChatApp() {
  const { user } = useAuth();
  const { roomId } = useParams<{ roomId: string }>();
  const navigate = useNavigate();

  const [rooms, setRooms] = useState<RoomValue[]>([]);
  const [messages, setMessages] = useState<MessageValue[]>([]);
  const [currentRoom, setCurrentRoom] = useState<RoomValue | null>(null);
  const [newMessage, setNewMessage] = useState('');
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newRoomName, setNewRoomName] = useState('');
  const [newRoomDesc, setNewRoomDesc] = useState('');

  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetchRooms();
  }, []);

  useEffect(() => {
    if (roomId) {
      fetchMessages(roomId);
      const room = rooms.find(r => r.id === roomId);
      if (room) setCurrentRoom(room);
      else {
        // Find room details if not in list
        // Currently we don't have a getRoom endpoint, so we rely on the list
      }
    } else {
      setCurrentRoom(null);
      setMessages([]);
    }
  }, [roomId, rooms]);

  // Scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const fetchRooms = async () => {
    try {
      const data = await roomApi.getRooms();
      // Swagger says it returns RoomValue[][] for some reason. Assuming the first array contains the rooms.
      if (Array.isArray(data) && data.length > 0) {
        setRooms(Array.isArray(data[0]) ? data[0] : data as any);
      } else {
        setRooms([]);
      }
    } catch (error) {
      console.error('Failed to fetch rooms', error);
    }
  };

  const fetchMessages = async (id: string) => {
    try {
      const data = await messageApi.getMessages(id, { sort_order: 'asc' });
      setMessages(data || []);
    } catch (error) {
      console.error('Failed to fetch messages', error);
    }
  };

  const handleSendMessage = async (e: React.SubmitEvent) => {
    e.preventDefault();
    if (!newMessage.trim() || !roomId) return;

    const content = newMessage;
    setNewMessage(''); // optimistic clear

    try {
      const msg = await messageApi.sendMessage(roomId, {
        content,
        message_type: 'text'
      });
      setMessages(prev => [...prev, msg]);
    } catch (error) {
      console.error('Failed to send message', error);
      // could handle error feedback here
    }
  };

  const handleCreateRoom = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newRoomName.trim() || !user) return;

    try {
      const newRoom = await roomApi.createRoom({
        name: newRoomName,
        description: newRoomDesc,
        is_group: true,
        owner: user.id
      });
      setShowCreateModal(false);
      setNewRoomName('');
      setNewRoomDesc('');
      fetchRooms(); // refresh list
      if (newRoom.id) {
        navigate(`/chat/${newRoom.id}`);
      }
    } catch (error) {
      console.error('Failed to create room', error);
    }
  };

  const handleLogout = () => {
    authApi.logout();
    navigate('/login');
  };

  const formatTime = (isoString?: string) => {
    if (!isoString) return '';
    const date = new Date(isoString);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  return (
    <div className="chat-layout">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <div className="user-profile">
            <div className="avatar">
              {user?.username?.charAt(0).toUpperCase() || 'U'}
            </div>
            <div className="user-info">
              <h3>{user?.username || 'User'}</h3>
              <p>Online</p>
            </div>
          </div>
          <button className="btn btn-secondary" onClick={handleLogout} title="Logout" style={{ padding: '0.5rem' }}>
            <LogOut size={16} />
          </button>
        </div>

        <div className="rooms-list">
          <div className="rooms-header">
            <span>Channels</span>
            <button
              className="btn"
              style={{ padding: '0.25rem', background: 'transparent', color: 'var(--text-secondary)' }}
              onClick={() => setShowCreateModal(true)}
            >
              <Plus size={16} />
            </button>
          </div>

          {rooms.map(room => (
            <Link
              key={room.id}
              to={`/chat/${room.id}`}
              className={`room-item ${room.id === roomId ? 'active' : ''}`}
            >
              <div className="room-icon">
                {room.config?.room_type === 'private' ? <User size={18} /> : <Hash size={18} />}
              </div>
              <div className="room-details">
                <div className="room-name">{room.meta?.name || 'Unnamed Room'}</div>
              </div>
            </Link>
          ))}
        </div>
      </aside>

      {/* Main Chat Area */}
      {roomId ? (
        <main className="chat-area">
          <header className="chat-header">
            <div className="chat-header-info">
              <div className="avatar" style={{ width: 36, height: 36, fontSize: '1rem' }}>
                <Hash size={18} />
              </div>
              <div>
                <h2 className="chat-title">{currentRoom?.meta?.name || 'Loading...'}</h2>
                <p className="chat-subtitle">{currentRoom?.meta?.description || 'No description'}</p>
              </div>
            </div>
            <div className="chat-actions">
              <button className="btn btn-secondary" style={{ padding: '0.5rem' }}>
                <Info size={18} />
              </button>
            </div>
          </header>

          <div className="messages-container">
            {messages.length === 0 ? (
              <div className="empty-chat">
                <p>No messages yet. Say hello!</p>
              </div>
            ) : (
              messages.map(msg => {
                const isSentByMe = msg.sender_id === user?.id;
                return (
                  <div key={msg.id} className={`message-wrapper ${isSentByMe ? 'sent' : 'received'} animate-fade-in`}>
                    {!isSentByMe && <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '0.25rem', marginLeft: '0.5rem' }}>User {msg.sender_id?.slice(0, 5)}</span>}
                    <div className="message-bubble">
                      {msg.content}
                    </div>
                    <div className="message-time">
                      {formatTime(msg.created_at)}
                    </div>
                  </div>
                );
              })
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="message-input-area">
            <form className="message-form" onSubmit={handleSendMessage}>
              <input
                type="text"
                className="message-input"
                placeholder="Type a message..."
                value={newMessage}
                onChange={e => setNewMessage(e.target.value)}
              />
              <button type="submit" className="send-btn" disabled={!newMessage.trim()}>
                <Send size={18} style={{ marginLeft: '-2px' }} />
              </button>
            </form>
          </div>
        </main>
      ) : (
        <main className="chat-area">
          <div className="empty-chat">
            <div className="empty-icon">
              <MessagesSquare size={32} />
            </div>
            <h2>Welcome to NatterNet</h2>
            <p>Select a room from the sidebar or create a new one to start chatting.</p>
          </div>
        </main>
      )}

      {/* Create Room Modal */}
      {showCreateModal && (
        <div className="modal-overlay">
          <div className="glass-panel modal-content animate-fade-in">
            <div className="modal-header">
              <h2 className="chat-title">Create Channel</h2>
              <button className="modal-close" onClick={() => setShowCreateModal(false)}>
                <X size={20} />
              </button>
            </div>
            <form className="auth-form" onSubmit={handleCreateRoom}>
              <div className="input-group">
                <label className="input-label">Channel Name</label>
                <input
                  className="input"
                  value={newRoomName}
                  onChange={e => setNewRoomName(e.target.value)}
                  placeholder="e.g. general"
                  required
                />
              </div>
              <div className="input-group">
                <label className="input-label">Description (Optional)</label>
                <input
                  className="input"
                  value={newRoomDesc}
                  onChange={e => setNewRoomDesc(e.target.value)}
                  placeholder="What is this channel about?"
                />
              </div>
              <button type="submit" className="btn btn-primary" style={{ marginTop: '1rem' }}>
                Create Channel
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
