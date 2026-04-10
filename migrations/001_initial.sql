-- SoundsRight initial schema
-- Requires: pgvector extension, uuid-ossp extension

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";

-- Clients
CREATE TABLE clients (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    slug TEXT NOT NULL UNIQUE,
    score_delta_threshold INT NOT NULL DEFAULT 3,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_clients_slug ON clients (slug);

-- Corpus entries (voice samples, transcripts, existing content)
CREATE TABLE corpus_entries (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    client_id UUID NOT NULL REFERENCES clients (id) ON DELETE CASCADE,
    source_type TEXT NOT NULL,
    raw_text TEXT NOT NULL,
    embedding VECTOR(1536),
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_corpus_entries_client_id ON corpus_entries (client_id);
CREATE INDEX idx_corpus_entries_source_type ON corpus_entries (client_id, source_type);

-- Style analyses (LLM-generated voice profiles)
CREATE TABLE style_analyses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    client_id UUID NOT NULL REFERENCES clients (id) ON DELETE CASCADE,
    version INT NOT NULL,
    analysis JSONB NOT NULL,
    model TEXT NOT NULL,
    cost_usd NUMERIC(10, 6) NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (client_id, version)
);

CREATE INDEX idx_style_analyses_client_id ON style_analyses (client_id);

-- Rubric dimensions (scoring criteria per client)
CREATE TABLE rubric_dimensions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    client_id UUID NOT NULL REFERENCES clients (id) ON DELETE CASCADE,
    rubric_version INT NOT NULL,
    name TEXT NOT NULL,
    label TEXT NOT NULL,
    description TEXT NOT NULL,
    weight FLOAT NOT NULL DEFAULT 1.0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_rubric_dimensions_client_id ON rubric_dimensions (client_id);
CREATE INDEX idx_rubric_dimensions_version ON rubric_dimensions (client_id, rubric_version);

-- Artifacts (generated content)
CREATE TABLE artifacts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    client_id UUID NOT NULL REFERENCES clients (id) ON DELETE CASCADE,
    prompt TEXT NOT NULL,
    generated_text TEXT NOT NULL,
    embedding VECTOR(1536),
    model TEXT NOT NULL,
    rubric_version INT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending_score',
    cost_usd NUMERIC(10, 6) NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_artifacts_client_id ON artifacts (client_id);
CREATE INDEX idx_artifacts_status ON artifacts (status);

-- Scores (per-dimension ratings for artifacts)
CREATE TABLE scores (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    artifact_id UUID NOT NULL REFERENCES artifacts (id) ON DELETE CASCADE,
    dimension_id UUID NOT NULL REFERENCES rubric_dimensions (id) ON DELETE CASCADE,
    score INT NOT NULL CHECK (score >= 1 AND score <= 10),
    scorer_type TEXT NOT NULL,
    scorer_id TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_scores_artifact_id ON scores (artifact_id);
CREATE INDEX idx_scores_dimension_id ON scores (dimension_id);

-- Auth tokens (API access per client)
CREATE TABLE auth_tokens (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    client_id UUID NOT NULL REFERENCES clients (id) ON DELETE CASCADE,
    token TEXT NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_auth_tokens_client_id ON auth_tokens (client_id);
CREATE INDEX idx_auth_tokens_token ON auth_tokens (token);

-- Preference pairs (human comparative judgements)
CREATE TABLE preference_pairs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    client_id UUID NOT NULL REFERENCES clients (id) ON DELETE CASCADE,
    chosen_id UUID NOT NULL REFERENCES artifacts (id) ON DELETE CASCADE,
    rejected_id UUID NOT NULL REFERENCES artifacts (id) ON DELETE CASCADE,
    derived_from TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_preference_pairs_client_id ON preference_pairs (client_id);
