"""애플리케이션 레벨 필드 암호화 (AES-256-GCM)."""

from __future__ import annotations

import base64
import hashlib
import os
from functools import lru_cache

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_VERSION = "v1"
_NONCE_SIZE = 12


class FieldCipher:
    """문자열 필드를 암호화/복호화한다.

    키는 설정 문자열을 SHA-256으로 해시해 32바이트 AES 키로 사용한다.
    운영 환경에서는 KMS 등으로 키를 관리하고 이 클래스를 교체하는 것을 권장한다.
    """

    def __init__(self, secret: str) -> None:
        if not secret:
            raise ValueError("encryption secret must not be empty")
        self._aead = AESGCM(hashlib.sha256(secret.encode("utf-8")).digest())

    def encrypt(self, plaintext: str, *, context: str = "") -> str:
        nonce = os.urandom(_NONCE_SIZE)
        ciphertext = self._aead.encrypt(
            nonce, plaintext.encode("utf-8"), context.encode("utf-8") or None
        )
        return f"{_VERSION}:" + base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")

    def decrypt(self, token: str, *, context: str = "") -> str:
        version, separator, payload = token.partition(":")
        if separator != ":" or version != _VERSION or not payload:
            raise ValueError("지원하지 않는 암호문 형식입니다.")
        raw = base64.urlsafe_b64decode(payload.encode("ascii"))
        nonce, ciphertext = raw[:_NONCE_SIZE], raw[_NONCE_SIZE:]
        return self._aead.decrypt(
            nonce, ciphertext, context.encode("utf-8") or None
        ).decode("utf-8")


@lru_cache
def get_cipher() -> FieldCipher:
    from app.core.config import get_settings

    return FieldCipher(get_settings().encryption_key)
