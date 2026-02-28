-- Enable the pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- A-Mem: Agentic Memory storage with pgvector embeddings
-- This table stores atomized memory nodes with their vector embeddings
-- for cosine-similarity retrieval, replacing ChromaDB.

CREATE TABLE IF NOT EXISTS amem_memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    concept TEXT NOT NULL,
    content TEXT NOT NULL,
    tags TEXT[] DEFAULT '{}',
    embedding vector(1536),
    date TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Edge table for the Zettelkasten-style semantic links between memories
CREATE TABLE IF NOT EXISTS amem_edges (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    source_id UUID REFERENCES amem_memories(id) ON DELETE CASCADE,
    target_id UUID REFERENCES amem_memories(id) ON DELETE CASCADE,
    edge_type TEXT NOT NULL DEFAULT 'synthesized_from',
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Index for fast vector similarity search (hnsw works on empty tables)
CREATE INDEX IF NOT EXISTS amem_memories_embedding_idx
    ON amem_memories USING hnsw (embedding vector_cosine_ops);

-- Index for fast user_id lookups
CREATE INDEX IF NOT EXISTS amem_memories_user_idx ON amem_memories(user_id);
CREATE INDEX IF NOT EXISTS amem_edges_user_idx ON amem_edges(user_id);

-- RPC function for cosine similarity search
CREATE OR REPLACE FUNCTION match_memories(
    query_embedding vector(1536),
    match_user_id UUID,
    match_count INT DEFAULT 5,
    match_threshold FLOAT DEFAULT 0.7
)
RETURNS TABLE (
    id UUID,
    concept TEXT,
    content TEXT,
    tags TEXT[],
    date TEXT,
    similarity FLOAT
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT
        m.id,
        m.concept,
        m.content,
        m.tags,
        m.date,
        1 - (m.embedding <=> query_embedding) AS similarity
    FROM amem_memories m
    WHERE m.user_id = match_user_id
      AND m.embedding IS NOT NULL
      AND 1 - (m.embedding <=> query_embedding) > match_threshold
    ORDER BY m.embedding <=> query_embedding
    LIMIT match_count;
END;
$$;
