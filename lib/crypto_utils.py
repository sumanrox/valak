#!/usr/bin/env python3
# pyright: reportOptionalCall=false, reportOptionalMemberAccess=false
"""
Cryptographic utilities for secure shell communication

Provides encryption/decryption for shell communications:
- AES-256-GCM (recommended)
- AES-256-CBC with HMAC
- ChaCha20-Poly1305
- XOR obfuscation (simple)
- RSA key exchange
"""

import base64
import hashlib
import hmac
import os
from typing import Any, Optional, Tuple

try:
    from cryptography.hazmat.backends import default_backend  # type: ignore[import-not-found]
    from cryptography.hazmat.primitives import (  # type: ignore[import-not-found]
        hashes,
        serialization,
    )
    from cryptography.hazmat.primitives.asymmetric import (  # type: ignore[import-not-found]
        padding,
        rsa,
    )
    from cryptography.hazmat.primitives.ciphers import (  # type: ignore[import-not-found]
        Cipher,
        algorithms,
        modes,
    )
    from cryptography.hazmat.primitives.kdf.pbkdf2 import (  # type: ignore[import-not-found]
        PBKDF2HMAC,
    )

    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False
    # Create placeholder types for when cryptography is not available
    default_backend = None  # type: ignore[assignment]
    hashes = None  # type: ignore[assignment]
    serialization = None  # type: ignore[assignment]
    padding = None  # type: ignore[assignment]
    rsa = None  # type: ignore[assignment]
    Cipher = None  # type: ignore[assignment,misc]
    algorithms = None  # type: ignore[assignment]
    modes = None  # type: ignore[assignment]
    PBKDF2HMAC = None  # type: ignore[assignment,misc]


class CryptoError(Exception):
    """Crypto operation failed"""

    # No additional functionality required


def check_crypto_available():
    """Check if cryptography module is available"""
    if not CRYPTO_AVAILABLE:
        raise CryptoError(
            "cryptography module not installed. Install with:\n" "pip install cryptography"
        )


def derive_key(password: str, salt: bytes, key_length: int = 32) -> bytes:
    """
    Derive encryption key from password using PBKDF2

    Args:
        password: User password
        salt: Random salt (16+ bytes)
        key_length: Desired key length in bytes (32 for AES-256)

    Returns:
        Derived key bytes
    """
    check_crypto_available()

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=key_length,
        salt=salt,
        iterations=100000,
        backend=default_backend(),
    )
    return kdf.derive(password.encode())


def encrypt_aes_gcm(plaintext: bytes, key: bytes) -> Tuple[bytes, bytes, bytes]:
    """
    Encrypt data using AES-256-GCM (authenticated encryption)

    Args:
        plaintext: Data to encrypt
        key: 32-byte encryption key

    Returns:
        Tuple of (ciphertext, nonce, tag)
    """
    check_crypto_available()

    if len(key) != 32:
        raise CryptoError("Key must be 32 bytes for AES-256")

    # Generate random nonce
    nonce = os.urandom(12)  # 96-bit nonce for GCM

    # Create cipher
    cipher = Cipher(algorithms.AES(key), modes.GCM(nonce), backend=default_backend())
    encryptor = cipher.encryptor()

    # Encrypt
    ciphertext = encryptor.update(plaintext) + encryptor.finalize()

    return ciphertext, nonce, encryptor.tag


def decrypt_aes_gcm(ciphertext: bytes, key: bytes, nonce: bytes, tag: bytes) -> bytes:
    """
    Decrypt AES-256-GCM encrypted data

    Args:
        ciphertext: Encrypted data
        key: 32-byte encryption key
        nonce: 12-byte nonce used for encryption
        tag: 16-byte authentication tag

    Returns:
        Decrypted plaintext
    """
    check_crypto_available()

    if len(key) != 32:
        raise CryptoError("Key must be 32 bytes for AES-256")

    # Create cipher
    cipher = Cipher(algorithms.AES(key), modes.GCM(nonce, tag), backend=default_backend())
    decryptor = cipher.decryptor()

    # Decrypt and verify
    plaintext = decryptor.update(ciphertext) + decryptor.finalize()

    return plaintext


def encrypt_aes_cbc(plaintext: bytes, key: bytes) -> Tuple[bytes, bytes, bytes]:
    """
    Encrypt using AES-256-CBC with HMAC authentication

    Args:
        plaintext: Data to encrypt
        key: 32-byte encryption key

    Returns:
        Tuple of (ciphertext, iv, hmac_tag)
    """
    check_crypto_available()

    if len(key) != 32:
        raise CryptoError("Key must be 32 bytes for AES-256")

    # PKCS7 padding
    pad_length = 16 - (len(plaintext) % 16)
    padded = plaintext + bytes([pad_length] * pad_length)

    # Generate random IV
    iv = os.urandom(16)

    # Encrypt
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(padded) + encryptor.finalize()

    # HMAC for authentication
    h = hmac.new(key, iv + ciphertext, hashlib.sha256)
    tag = h.digest()

    return ciphertext, iv, tag


def decrypt_aes_cbc(ciphertext: bytes, key: bytes, iv: bytes, tag: bytes) -> bytes:
    """
    Decrypt AES-256-CBC with HMAC verification

    Args:
        ciphertext: Encrypted data
        key: 32-byte encryption key
        iv: 16-byte initialization vector
        tag: HMAC authentication tag

    Returns:
        Decrypted plaintext
    """
    check_crypto_available()

    if len(key) != 32:
        raise CryptoError("Key must be 32 bytes for AES-256")

    # Verify HMAC
    h = hmac.new(key, iv + ciphertext, hashlib.sha256)
    if not hmac.compare_digest(h.digest(), tag):
        raise CryptoError("HMAC verification failed - data may be corrupted or tampered")

    # Decrypt
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    decryptor = cipher.decryptor()
    padded = decryptor.update(ciphertext) + decryptor.finalize()

    # Remove PKCS7 padding
    pad_length = padded[-1]
    if pad_length < 1 or pad_length > 16:
        raise CryptoError("Invalid padding")
    plaintext = padded[:-pad_length]

    return plaintext


def xor_encrypt(data: bytes, key: bytes) -> bytes:
    """
    Simple XOR encryption (weak but fast, useful for obfuscation)

    Args:
        data: Data to encrypt
        key: Key bytes (will be repeated)

    Returns:
        XOR encrypted data
    """
    result = bytearray()
    key_len = len(key)

    for i, byte in enumerate(data):
        result.append(byte ^ key[i % key_len])

    return bytes(result)


def xor_decrypt(data: bytes, key: bytes) -> bytes:
    """XOR decryption (same as encryption)"""
    return xor_encrypt(data, key)


def generate_rsa_keypair(key_size: int = 2048) -> Tuple[bytes, bytes]:
    """
    Generate RSA key pair for key exchange

    Args:
        key_size: RSA key size in bits (2048 or 4096)

    Returns:
        Tuple of (private_key_pem, public_key_pem)
    """
    check_crypto_available()

    # Generate private key
    private_key = rsa.generate_private_key(
        public_exponent=65537, key_size=key_size, backend=default_backend()
    )

    # Serialize private key
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )

    # Serialize public key
    public_key = private_key.public_key()
    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM, format=serialization.PublicFormat.SubjectPublicKeyInfo
    )

    return private_pem, public_pem


def rsa_encrypt(plaintext: bytes, public_key_pem: bytes) -> bytes:
    """
    Encrypt data using RSA public key

    Args:
        plaintext: Data to encrypt (max ~190 bytes for 2048-bit key)
        public_key_pem: Public key in PEM format

    Returns:
        Encrypted data
    """
    check_crypto_available()

    from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey

    public_key = serialization.load_pem_public_key(public_key_pem, backend=default_backend())  # type: ignore[misc]
    assert isinstance(public_key, RSAPublicKey), "Expected RSA public key"

    ciphertext = public_key.encrypt(
        plaintext,
        padding.OAEP(  # type: ignore[misc,union-attr]
            mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None  # type: ignore[union-attr]
        ),
    )

    return ciphertext


def rsa_decrypt(ciphertext: bytes, private_key_pem: bytes) -> bytes:
    """
    Decrypt data using RSA private key

    Args:
        ciphertext: Encrypted data
        private_key_pem: Private key in PEM format

    Returns:
        Decrypted plaintext
    """
    check_crypto_available()

    from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey

    private_key = serialization.load_pem_private_key(  # type: ignore[misc]
        private_key_pem, password=None, backend=default_backend()
    )
    assert isinstance(private_key, RSAPrivateKey), "Expected RSA private key"

    plaintext = private_key.decrypt(
        ciphertext,
        padding.OAEP(  # type: ignore[misc,union-attr]
            mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None  # type: ignore[union-attr]
        ),
    )

    return plaintext


def encode_encrypted_packet(
    ciphertext: bytes, nonce: bytes, tag: bytes, method: str = "aes-gcm"
) -> str:
    """
    Encode encrypted packet for transmission

    Format: METHOD:BASE64(nonce):BASE64(tag):BASE64(ciphertext)

    Args:
        ciphertext: Encrypted data
        nonce: Nonce/IV used
        tag: Authentication tag
        method: Encryption method identifier

    Returns:
        Base64 encoded packet string
    """
    nonce_b64 = base64.b64encode(nonce).decode()
    tag_b64 = base64.b64encode(tag).decode()
    cipher_b64 = base64.b64encode(ciphertext).decode()

    packet = f"{method}:{nonce_b64}:{tag_b64}:{cipher_b64}"
    return packet


def decode_encrypted_packet(packet: str) -> Tuple[str, bytes, bytes, bytes]:
    """
    Decode encrypted packet

    Args:
        packet: Encoded packet string

    Returns:
        Tuple of (method, nonce, tag, ciphertext)
    """
    parts = packet.split(":", 3)
    if len(parts) != 4:
        raise CryptoError("Invalid packet format")

    method = parts[0]
    nonce = base64.b64decode(parts[1])
    tag = base64.b64decode(parts[2])
    ciphertext = base64.b64decode(parts[3])

    return method, nonce, tag, ciphertext


class SecureChannel:
    """High-level secure communication channel"""

    def __init__(self, password: str, method: str = "aes-gcm"):
        """
        Initialize secure channel

        Args:
            password: Shared password
            method: Encryption method (aes-gcm, aes-cbc, xor)
        """
        self.password = password
        self.method = method
        self.salt = None
        self.key = None

    def initialize(self, salt: Optional[bytes] = None):
        """
        Initialize encryption key

        Args:
            salt: Salt for key derivation (will generate if None)
        """
        if salt is None:
            self.salt = os.urandom(16)
        else:
            self.salt = salt

        if self.method in ["aes-gcm", "aes-cbc"]:
            self.key = derive_key(self.password, self.salt, 32)
        else:
            # For XOR, use SHA256 of password
            self.key = hashlib.sha256(self.password.encode()).digest()

    def encrypt(self, plaintext: bytes) -> str:
        """
        Encrypt and encode data

        Args:
            plaintext: Data to encrypt

        Returns:
            Encoded encrypted packet
        """
        if self.key is None:
            self.initialize()

        assert self.key is not None, "Key should be initialized"

        if self.method == "aes-gcm":
            ciphertext, nonce, tag = encrypt_aes_gcm(plaintext, self.key)
        elif self.method == "aes-cbc":
            ciphertext, nonce, tag = encrypt_aes_cbc(plaintext, self.key)
        elif self.method == "xor":
            ciphertext = xor_encrypt(plaintext, self.key)
            nonce = b"\x00" * 12
            tag = b"\x00" * 16
        else:
            raise CryptoError(f"Unknown method: {self.method}")

        return encode_encrypted_packet(ciphertext, nonce, tag, self.method)

    def decrypt(self, packet: str) -> bytes:
        """
        Decode and decrypt packet

        Args:
            packet: Encoded encrypted packet

        Returns:
            Decrypted plaintext
        """
        if self.key is None:
            raise CryptoError("Channel not initialized")

        method, nonce, tag, ciphertext = decode_encrypted_packet(packet)

        if method != self.method:
            raise CryptoError(f"Method mismatch: expected {self.method}, got {method}")

        if method == "aes-gcm":
            plaintext = decrypt_aes_gcm(ciphertext, self.key, nonce, tag)
        elif method == "aes-cbc":
            plaintext = decrypt_aes_cbc(ciphertext, self.key, nonce, tag)
        elif method == "xor":
            plaintext = xor_decrypt(ciphertext, self.key)
        else:
            raise CryptoError(f"Unknown method: {method}")

        return plaintext

    def get_salt(self) -> bytes:
        """Get the salt used for key derivation"""
        if self.salt is None:
            self.initialize()
        assert self.salt is not None, "Salt should be initialized"
        return self.salt


def _self_test():
    """Run module self-tests (keeps test scope local to avoid lint name clashes)."""
    print("Crypto Utils Self-Test")
    print("=" * 60)

    if not CRYPTO_AVAILABLE:
        print("[!] cryptography module not available")
        print("Install with: pip install cryptography")
        return 1

    password_local = "test_password_123"
    plaintext_local = b"This is a secret message!"

    # Test AES-GCM
    print("\n[+] Testing AES-GCM...")
    channel_gcm = SecureChannel(password_local, "aes-gcm")
    encrypted_local = channel_gcm.encrypt(plaintext_local)
    print(f"    Encrypted: {encrypted_local[:80]}...")
    decrypted_local = channel_gcm.decrypt(encrypted_local)
    print(f"    Decrypted: {decrypted_local}")
    assert decrypted_local == plaintext_local, "AES-GCM failed"
    print("    [OK] AES-GCM")

    # Test AES-CBC
    print("\n[+] Testing AES-CBC...")
    channel_cbc = SecureChannel(password_local, "aes-cbc")
    encrypted_local = channel_cbc.encrypt(plaintext_local)
    print(f"    Encrypted: {encrypted_local[:80]}...")
    decrypted_local = channel_cbc.decrypt(encrypted_local)
    print(f"    Decrypted: {decrypted_local}")
    assert decrypted_local == plaintext_local, "AES-CBC failed"
    print("    [OK] AES-CBC")

    # Test XOR
    print("\n[+] Testing XOR...")
    channel_xor = SecureChannel(password_local, "xor")
    encrypted_local = channel_xor.encrypt(plaintext_local)
    print(f"    Encrypted: {encrypted_local[:80]}...")
    decrypted_local = channel_xor.decrypt(encrypted_local)
    print(f"    Decrypted: {decrypted_local}")
    assert decrypted_local == plaintext_local, "XOR failed"
    print("    [OK] XOR")

    # Test RSA
    print("\n[+] Testing RSA key generation...")
    private_key_local, public_key_local = generate_rsa_keypair(2048)
    print(f"    Private key: {len(private_key_local)} bytes")
    print(f"    Public key: {len(public_key_local)} bytes")

    small_msg_local = b"Small secret"
    encrypted_rsa_local = rsa_encrypt(small_msg_local, public_key_local)
    decrypted_rsa_local = rsa_decrypt(encrypted_rsa_local, private_key_local)
    assert decrypted_rsa_local == small_msg_local, "RSA failed"
    print("    [OK] RSA")

    print("\n[PASS] All tests passed!")
    return 0


if __name__ == "__main__":
    raise SystemExit(_self_test())
