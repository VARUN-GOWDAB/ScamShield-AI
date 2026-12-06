"""Authenticated file storage and a cross-process lock for encrypted SQLite images."""

import os
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile

from cryptography.fernet import Fernet, InvalidToken

from backend.app import config

MAGIC = b"SCAMSHIELD-FERNET-1\n"
_mutex = threading.Lock()


class StorageProtectionError(RuntimeError):
    pass


def cipher(key: str | None = None) -> Fernet:
    try:
        return Fernet((config.STORAGE_KEY if key is None else key).encode("ascii"))
    except (ValueError, UnicodeError):
        raise StorageProtectionError("A valid SCAMSHIELD_STORAGE_KEY is required.") from None


def enabled() -> bool:
    if config.STORAGE_ENCRYPTION not in {"on", "off"}:
        raise StorageProtectionError("Set SCAMSHIELD_STORAGE_ENCRYPTION to on or off.")
    if config.STORAGE_ENCRYPTION == "on":
        cipher()
        return True
    return False


def seal(data: bytes, key: str | None = None) -> bytes:
    return MAGIC + cipher(key).encrypt(data)


def unseal(data: bytes, key: str | None = None) -> bytes:
    if not data.startswith(MAGIC):
        raise StorageProtectionError("Expected encrypted storage. Use the offline migration command.")
    try:
        return cipher(key).decrypt(data[len(MAGIC):])
    except InvalidToken:
        raise StorageProtectionError("Storage key is incorrect or encrypted data is damaged.") from None


def read(path: Path) -> bytes:
    data = path.read_bytes()
    if enabled():
        return unseal(data)
    if data.startswith(MAGIC):
        raise StorageProtectionError("Encrypted storage requires encryption mode and its original key.")
    return data


def atomic_write(path: Path, data: bytes) -> None:
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            temporary.replace(path)
        finally:
            stream.close()
            temporary.unlink(missing_ok=True)


@contextmanager
def database_lock(path: Path):
    """Bounded OS lock shared by encrypted application operations and operator commands."""
    with _mutex:
        with (path.parent / (path.name + ".lock")).open("a+b") as stream:
            stream.seek(0)
            if not stream.read(1):
                stream.write(b"0")
                stream.flush()
            deadline = time.monotonic() + 5
            while True:
                try:
                    stream.seek(0)
                    if os.name == "nt":
                        import msvcrt
                        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                    else:
                        import fcntl
                        fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError:
                    if time.monotonic() >= deadline:
                        raise StorageProtectionError("Encrypted storage is busy. Retry later.") from None
                    time.sleep(.05)
            try:
                yield
            finally:
                stream.seek(0)
                if os.name == "nt":
                    msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
