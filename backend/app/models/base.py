"""Shared SQLAlchemy declarative base for backend models."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class whose metadata collects the backend model tables."""

