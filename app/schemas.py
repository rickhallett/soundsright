from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field


# --- Clients ---

class ClientCreate(BaseModel):
    name: str
    slug: str
    score_delta_threshold: int = 3


class ClientOut(BaseModel):
    id: UUID
    name: str
    slug: str
    score_delta_threshold: int
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Corpus ---

class CorpusEntryCreate(BaseModel):
    source_type: str
    raw_text: str
    metadata_: dict[str, Any] = Field(default_factory=dict, alias="metadata")


class CorpusEntryOut(BaseModel):
    id: UUID
    client_id: UUID
    source_type: str
    raw_text: str
    metadata_: dict[str, Any] = Field(alias="metadata")
    created_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


# --- Style Analysis ---

class StyleAnalysisOut(BaseModel):
    id: UUID
    client_id: UUID
    version: int
    analysis: dict[str, Any]
    model: str
    cost_usd: float
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Rubric ---

class RubricDimensionOut(BaseModel):
    id: UUID
    client_id: UUID
    rubric_version: int
    name: str
    label: str
    description: str
    weight: float
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Artifacts ---

class GenerateRequest(BaseModel):
    prompt: str
    rubric_version: int = 1


class ArtifactOut(BaseModel):
    id: UUID
    client_id: UUID
    prompt: str
    generated_text: str
    model: str
    rubric_version: int
    status: str
    cost_usd: float
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Scores ---

class ScoreCreate(BaseModel):
    dimension_id: UUID
    score: int = Field(ge=1, le=10)


class ScoreSubmission(BaseModel):
    scores: list[ScoreCreate]
    scorer_type: str = "human"
    scorer_id: str = ""


class ScoreOut(BaseModel):
    id: UUID
    artifact_id: UUID
    dimension_id: UUID
    score: int
    scorer_type: str
    scorer_id: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Preference Pairs ---

class PreferencePairOut(BaseModel):
    id: UUID
    client_id: UUID
    chosen_id: UUID
    rejected_id: UUID
    derived_from: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Auth ---

class TokenOut(BaseModel):
    id: UUID
    client_id: UUID
    token: str
    expires_at: datetime
    revoked_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Jobs ---

class JobStatus(BaseModel):
    job_id: str
    status: str
    detail: Optional[str] = None
