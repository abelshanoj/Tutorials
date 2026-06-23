#!/usr/bin/env python3
"""
Generate the RSA key pair for JWT signing.
Run once before starting the server:

    python scripts/generate_keys.py
"""

from pathlib import Path
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization


def main():
    keys_dir = Path(__file__).parent.parent / "keys"
    keys_dir.mkdir(exist_ok=True)

    priv_path = keys_dir / "private.pem"
    pub_path = keys_dir / "public.pem"

    if priv_path.exists() or pub_path.exists():
        answer = input("Key files already exist. Overwrite? [y/N]: ").strip().lower()
        if answer != "y":
            print("Aborted.")
            return

    print("Generating 2048-bit RSA key pair...")
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    priv_path.write_bytes(
        private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )

    pub_path.write_bytes(
        private_key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )

    print(f"  Private key → {priv_path}")
    print(f"  Public key  → {pub_path}")
    print()
    print("IMPORTANT: Never commit keys/private.pem to version control.")
    print("Add 'keys/' to your .gitignore.")


if __name__ == "__main__":
    main()
