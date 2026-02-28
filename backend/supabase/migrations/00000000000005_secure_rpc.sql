-- 00000000000005_secure_rpc.sql
-- CRITICAL SECURITY MIGRATION
-- Secures the match_memories RPC function against IDOR (Insecure Direct Object Reference).
-- Prevents a user from supplying another user's UUID and querying their memories.

DROP FUNCTION IF EXISTS match_memories(vector,uuid,integer);
DROP FUNCTION IF EXISTS match_memories(vector,uuid,integer,double precision);

CREATE OR REPLACE FUNCTION match_memories(
    query_embedding vector(1536),
    match_user_id UUID,
    match_count INT DEFAULT 5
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
SECURITY INVOKER -- Important: runs as the calling user, not a superuser
AS $$
BEGIN
    -- CRITICAL SECURITY CHECK: Ensure the caller is querying their own data.
    -- If using the Service Role Key (backend), auth.uid() is null, so we allow it.
    -- If using the Anon Key (frontend API), auth.uid() must match match_user_id.
    IF auth.uid() IS NOT NULL AND auth.uid() != match_user_id THEN
        RAISE EXCEPTION 'Unauthorized: You can only query your own memories.';
    END IF;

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
    ORDER BY m.embedding <=> query_embedding
    LIMIT match_count;
END;
$$;
