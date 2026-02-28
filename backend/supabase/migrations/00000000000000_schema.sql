-- 1. Pillars of Knowledge Library
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title TEXT NOT NULL,
    author TEXT,
    format_type TEXT, -- epub, pdf
    ingestion_status TEXT DEFAULT 'pending'
);

CREATE TABLE chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID REFERENCES sources(id),
    content TEXT,
    embedding vector(1536), -- pgvector
    start_point TEXT, -- page/token offset
    end_point TEXT
);

CREATE TABLE library_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID REFERENCES sources(id),
    type TEXT NOT NULL, -- 'concept', 'exercise'
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    structured_content JSONB, -- specific schema for UI rendering
    human_reviewed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE concept_prereq_edges (
    item_id UUID REFERENCES library_items(id), -- e.g., an exercise
    requires_item_id UUID REFERENCES library_items(id), -- e.g., a concept
    PRIMARY KEY(item_id, requires_item_id)
);

CREATE TABLE programs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID REFERENCES sources(id),
    title TEXT NOT NULL,
    description TEXT
);

CREATE TABLE program_steps (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    program_id UUID REFERENCES programs(id),
    item_id UUID REFERENCES library_items(id),
    day_offset INTEGER,
    week_offset INTEGER
);

-- 2. Daily Runtime State
CREATE TABLE user_enrollments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL, -- ties to auth.users in standard supabase setup
    program_id UUID REFERENCES programs(id),
    current_step_id UUID REFERENCES program_steps(id),
    status TEXT DEFAULT 'active',
    enrolled_at TIMESTAMPTZ DEFAULT now()
);

-- Event-sourced state logging
CREATE TABLE user_program_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    event_type TEXT NOT NULL, -- 'enrolled', 'advanced', 'switched_track', 'paused', 'added_supplement'
    reason TEXT,
    payload JSONB,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE core_summaries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    version INTEGER NOT NULL,
    structured_content JSONB NOT NULL, -- e.g., { background, themes, constraints, recent_trend }
    token_count INTEGER NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE check_in_instruments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    schema_definition JSONB NOT NULL -- Define UI for flexible ratings
);

CREATE TABLE journal_entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    date DATE NOT NULL,
    journal_text TEXT,
    instrument_id UUID REFERENCES check_in_instruments(id),
    instrument_response JSONB,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE daily_plans (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    target_date DATE NOT NULL,
    intro_message TEXT,
    primary_item_id UUID REFERENCES library_items(id),
    supplement_item_id UUID REFERENCES library_items(id),
    completed BOOLEAN DEFAULT FALSE
);
