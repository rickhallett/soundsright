import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db import Base


class Client(Base):
    __tablename__ = "clients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(Text, nullable=False)
    slug = Column(Text, nullable=False, unique=True)
    score_delta_threshold = Column(Integer, nullable=False, default=3)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    corpus_entries = relationship("CorpusEntry", back_populates="client", cascade="all, delete-orphan")
    style_analyses = relationship("StyleAnalysis", back_populates="client", cascade="all, delete-orphan")
    rubric_dimensions = relationship("RubricDimension", back_populates="client", cascade="all, delete-orphan")
    artifacts = relationship("Artifact", back_populates="client", cascade="all, delete-orphan")
    auth_tokens = relationship("AuthToken", back_populates="client", cascade="all, delete-orphan")
    preference_pairs = relationship("PreferencePair", back_populates="client", cascade="all, delete-orphan")


class CorpusEntry(Base):
    __tablename__ = "corpus_entries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    source_type = Column(Text, nullable=False)
    raw_text = Column(Text, nullable=False)
    embedding = Column(Vector(1536))
    metadata_ = Column("metadata", JSONB, nullable=False, server_default="{}")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    client = relationship("Client", back_populates="corpus_entries")


class StyleAnalysis(Base):
    __tablename__ = "style_analyses"
    __table_args__ = (
        UniqueConstraint("client_id", "version"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    version = Column(Integer, nullable=False)
    analysis = Column(JSONB, nullable=False)
    model = Column(Text, nullable=False)
    cost_usd = Column(Numeric(10, 6), nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    client = relationship("Client", back_populates="style_analyses")


class RubricDimension(Base):
    __tablename__ = "rubric_dimensions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    rubric_version = Column(Integer, nullable=False)
    name = Column(Text, nullable=False)
    label = Column(Text, nullable=False)
    description = Column(Text, nullable=False)
    weight = Column(Float, nullable=False, default=1.0)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    client = relationship("Client", back_populates="rubric_dimensions")
    scores = relationship("Score", back_populates="dimension", cascade="all, delete-orphan")


class Artifact(Base):
    __tablename__ = "artifacts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    prompt = Column(Text, nullable=False)
    generated_text = Column(Text, nullable=False)
    embedding = Column(Vector(1536))
    model = Column(Text, nullable=False)
    rubric_version = Column(Integer, nullable=False)
    status = Column(Text, nullable=False, default="pending_score")
    cost_usd = Column(Numeric(10, 6), nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    client = relationship("Client", back_populates="artifacts")
    scores = relationship("Score", back_populates="artifact", cascade="all, delete-orphan")
    chosen_pairs = relationship(
        "PreferencePair",
        foreign_keys="PreferencePair.chosen_id",
        back_populates="chosen",
        cascade="all, delete-orphan",
    )
    rejected_pairs = relationship(
        "PreferencePair",
        foreign_keys="PreferencePair.rejected_id",
        back_populates="rejected",
        cascade="all, delete-orphan",
    )


class Score(Base):
    __tablename__ = "scores"
    __table_args__ = (
        CheckConstraint("score >= 1 AND score <= 10", name="score_range_check"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    artifact_id = Column(UUID(as_uuid=True), ForeignKey("artifacts.id", ondelete="CASCADE"), nullable=False)
    dimension_id = Column(UUID(as_uuid=True), ForeignKey("rubric_dimensions.id", ondelete="CASCADE"), nullable=False)
    score = Column(Integer, nullable=False)
    scorer_type = Column(Text, nullable=False)
    scorer_id = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    artifact = relationship("Artifact", back_populates="scores")
    dimension = relationship("RubricDimension", back_populates="scores")


class AuthToken(Base):
    __tablename__ = "auth_tokens"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    token = Column(Text, nullable=False, unique=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    client = relationship("Client", back_populates="auth_tokens")


class PreferencePair(Base):
    __tablename__ = "preference_pairs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    chosen_id = Column(UUID(as_uuid=True), ForeignKey("artifacts.id", ondelete="CASCADE"), nullable=False)
    rejected_id = Column(UUID(as_uuid=True), ForeignKey("artifacts.id", ondelete="CASCADE"), nullable=False)
    derived_from = Column(Text)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    client = relationship("Client", back_populates="preference_pairs")
    chosen = relationship("Artifact", foreign_keys=[chosen_id], back_populates="chosen_pairs")
    rejected = relationship("Artifact", foreign_keys=[rejected_id], back_populates="rejected_pairs")
