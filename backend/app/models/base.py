"""Declarative base for the ORM models (P2-T03, ADR-004)."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
