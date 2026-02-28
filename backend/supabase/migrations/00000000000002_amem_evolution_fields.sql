-- A-Mem Audit Fix: Add missing fields from the paper
-- Adds: context, keywords, retrieval_count, evolution_history

ALTER TABLE amem_memories
ADD COLUMN IF NOT EXISTS context TEXT DEFAULT 'General',
ADD COLUMN IF NOT EXISTS keywords TEXT[] DEFAULT '{}',
ADD COLUMN IF NOT EXISTS retrieval_count INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS evolution_history JSONB DEFAULT '[]'::jsonb,
ADD COLUMN IF NOT EXISTS category TEXT DEFAULT 'Uncategorized',
ADD COLUMN IF NOT EXISTS last_accessed TIMESTAMPTZ DEFAULT now();

-- Update the match_memories function to return the new fields
DROP FUNCTION IF EXISTS match_memories(vector,uuid,int,float);
DROP FUNCTION IF EXISTS match_memories(vector,uuid,integer,double precision);

CREATE OR REPLACE FUNCTION match_memories(
    query_embedding vector(1536),
    match_user_id UUID,
    match_count INT DEFAULT 5,
    match_threshold FLOAT DEFAULT 0.3
)
RETURNS TABLE (
    id UUID,
    concept TEXT,
    content TEXT,
    context TEXT,
    keywords TEXT[],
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
        m.context,
        m.keywords,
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
