"""ORM models for the 11 tables of the reference DDL (P2-T03, ADR-004).

The schema itself comes only from the Alembic migrations, which run the DDL
unchanged; these classes describe the same tables for queries and are never
used to create them. tests/test_models.py compares them with the migrated
database (Alembic autogenerate must find no difference).

CHECK constraints live only in the database (design document 2.9) and are
not repeated here; the services validate input before writing.
"""

from app.models.base import Base
from app.models.labels import Label, NoteLabel
from app.models.notes import Note, NoteChecklistItem, NoteImage, NoteVersion
from app.models.users import (
    ContactChangeRequest,
    PendingRegistration,
    SessionRefreshToken,
    User,
    UserSession,
)

__all__ = [
    "Base",
    "ContactChangeRequest",
    "Label",
    "Note",
    "NoteChecklistItem",
    "NoteImage",
    "NoteLabel",
    "NoteVersion",
    "PendingRegistration",
    "SessionRefreshToken",
    "User",
    "UserSession",
]
