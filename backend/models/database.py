"""
SQLite database layer using SQLAlchemy async ORM.

Tables: fact_checks, claims, sources, evidence, contradictions, temporal_analysis.
All storage is local — no cloud databases.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import AsyncGenerator, Optional

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, relationship

from backend.config import get_settings

logger = logging.getLogger(__name__)


# ── Base ──────────────────────────────────────────────────────────────


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""
    pass


# ── ORM Models ───────────────────────────────────────────────────────


class FactCheckRecord(Base):
    """Top-level fact-check record."""
    __tablename__ = "fact_checks"

    id = Column(String, primary_key=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    input_type = Column(String, nullable=False)
    original_text = Column(Text, nullable=True)
    input_file = Column(String, nullable=True)
    overall_verdict = Column(String, nullable=True)
    overall_confidence = Column(Float, nullable=True)
    final_score = Column(Float, nullable=True)
    language = Column(String, default="en")
    status = Column(String, default="pending")
    error_message = Column(Text, nullable=True)
    total_duration_seconds = Column(Float, nullable=True)
    total_llm_calls = Column(Integer, default=0)
    total_web_searches = Column(Integer, default=0)
    report_json = Column(Text, nullable=True)

    # Relationships
    claims = relationship("ClaimRecord", back_populates="fact_check", cascade="all, delete-orphan")


class ClaimRecord(Base):
    """Individual claim extracted from a fact check."""
    __tablename__ = "claims"

    id = Column(Integer, primary_key=True, autoincrement=True)
    fact_check_id = Column(String, ForeignKey("fact_checks.id", ondelete="CASCADE"), nullable=False)
    claim_id = Column(String, nullable=False)  # e.g. C001
    claim_text = Column(Text, nullable=False)
    claim_type = Column(String, default="factual")
    importance = Column(String, default="medium")
    verdict = Column(String, nullable=True)
    confidence = Column(Float, nullable=True)
    reasoning = Column(Text, nullable=True)

    # Relationships
    fact_check = relationship("FactCheckRecord", back_populates="claims")
    sources = relationship("SourceRecord", back_populates="claim", cascade="all, delete-orphan")
    evidence_items = relationship("EvidenceRecord", back_populates="claim", cascade="all, delete-orphan")
    contradictions = relationship("ContradictionRecord", back_populates="claim", cascade="all, delete-orphan")
    temporal = relationship("TemporalRecord", back_populates="claim", cascade="all, delete-orphan")


class SourceRecord(Base):
    """A source retrieved during web research."""
    __tablename__ = "sources"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(Integer, ForeignKey("claims.id", ondelete="CASCADE"), nullable=False)
    title = Column(Text, nullable=True)
    url = Column(Text, nullable=True)
    publisher = Column(String, nullable=True)
    publication_date = Column(String, nullable=True)
    retrieved_at = Column(DateTime, default=datetime.utcnow)
    source_type = Column(String, default="unknown")
    source_tier = Column(Integer, default=5)
    credibility_score = Column(Float, default=0.2)
    snippet = Column(Text, nullable=True)

    # Relationships
    claim = relationship("ClaimRecord", back_populates="sources")


class EvidenceRecord(Base):
    """Evidence assessment linking a claim to a source."""
    __tablename__ = "evidence"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(Integer, ForeignKey("claims.id", ondelete="CASCADE"), nullable=False)
    source_url = Column(Text, nullable=True)
    relation = Column(String, nullable=False)
    strength = Column(Float, default=0.0)
    reason = Column(Text, nullable=True)

    # Relationships
    claim = relationship("ClaimRecord", back_populates="evidence_items")


class ContradictionRecord(Base):
    """A contradiction detected between sources for a claim."""
    __tablename__ = "contradictions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(Integer, ForeignKey("claims.id", ondelete="CASCADE"), nullable=False)
    source_a = Column(Text, nullable=True)
    source_b = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    resolution = Column(Text, nullable=True)

    # Relationships
    claim = relationship("ClaimRecord", back_populates="contradictions")


class TemporalRecord(Base):
    """Temporal analysis for a claim."""
    __tablename__ = "temporal_analysis"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(Integer, ForeignKey("claims.id", ondelete="CASCADE"), nullable=False)
    event_time = Column(String, nullable=True)
    publication_time = Column(String, nullable=True)
    temporal_status = Column(String, default="UNCONFIRMED")
    reason = Column(Text, nullable=True)

    # Relationships
    claim = relationship("ClaimRecord", back_populates="temporal")


# ── Database Engine & Session ─────────────────────────────────────────


_engine = None
_session_factory = None


async def init_db(db_path: Optional[str] = None) -> None:
    """Initialize the database engine and create all tables."""
    global _engine, _session_factory

    if db_path is None:
        settings = get_settings()
        db_path = settings.sqlite_db_path

    # Ensure parent directory exists
    from pathlib import Path
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    database_url = f"sqlite+aiosqlite:///{db_path}"
    _engine = create_async_engine(database_url, echo=False)
    _session_factory = async_sessionmaker(_engine, expire_on_commit=False)

    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    logger.info("Database initialized at %s", db_path)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session."""
    if _session_factory is None:
        await init_db()
    async with _session_factory() as session:
        yield session


async def get_session_direct() -> AsyncSession:
    """Get a database session directly (caller manages lifecycle)."""
    if _session_factory is None:
        await init_db()
    return _session_factory()


async def close_db() -> None:
    """Close the database engine."""
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None
