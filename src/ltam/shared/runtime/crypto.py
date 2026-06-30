"""Cryptographic helper abstraction.

This module provides deterministic JSON hashing, HMAC signing, signature
verification, nonce generation, and id generation for the simulated LTAM
runtime. It is intentionally independent from all innovation-specific modules
so the implementation can later be replaced by real SGX-held keys.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import uuid
from typing import Any


DEFAULT_SIGNING_KEY = b"ltam-local-simulation-key"


def canonical_json(data: Any) -> str:
    """Serialize data into deterministic compact JSON text."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def stable_hash(data: Any) -> str:
    """Return a stable SHA-256 hash for JSON-serializable data."""
    encoded = canonical_json(data).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def hash_text(value: str) -> str:
    """Return a SHA-256 hash for a raw text value."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def generate_nonce(num_bytes: int = 16) -> str:
    """Generate a cryptographically random nonce as hex text."""
    return secrets.token_hex(num_bytes)


def new_id(prefix: str) -> str:
    """Generate a compact unique id with a human-readable prefix."""
    return f"{prefix}_{uuid.uuid4().hex}"


def sign_payload(payload: Any, key: bytes = DEFAULT_SIGNING_KEY) -> str:
    """Sign a JSON-serializable payload with HMAC-SHA256."""
    encoded = canonical_json(payload).encode("utf-8")
    return hmac.new(key, encoded, hashlib.sha256).hexdigest()


def verify_signature(
    payload: Any,
    signature: str,
    key: bytes = DEFAULT_SIGNING_KEY,
) -> bool:
    """Return True when the HMAC signature matches the payload."""
    expected = sign_payload(payload, key)
    return hmac.compare_digest(expected, signature)
