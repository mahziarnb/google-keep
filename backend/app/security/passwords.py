"""Password hashing with Argon2id (NFR-001, design document 3.1).

argon2-cffi's defaults are Argon2id with the RFC 9106 low-memory profile
(3 passes, 64 MiB, 4 lanes) and a fresh random salt for every hash. bcrypt
is not used: a 64-character password in Persian letters is longer than its
72-byte limit.

Hashing is slow on purpose, so the API calls the async versions, which run
it in a worker thread outside any database transaction. The plain password
is never stored, logged or put in an error.
"""

import anyio
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Return an encoded Argon2id hash ($argon2id$v=19$...) with its own salt."""
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """True if `password` matches; False for a wrong password or a broken hash."""
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    """True if the hash was made with weaker parameters than the current ones."""
    return _hasher.check_needs_rehash(password_hash)


async def hash_password_async(password: str) -> str:
    return await anyio.to_thread.run_sync(hash_password, password)


async def verify_password_async(password_hash: str, password: str) -> bool:
    return await anyio.to_thread.run_sync(verify_password, password_hash, password)
