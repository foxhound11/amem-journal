-- 00000000000004_enable_rls.sql
-- CRITICAL SECURITY MIGRATION
-- Enables Row Level Security (RLS) on all user data tables to prevent data leaks.

-- 1. Enable RLS on all tables
ALTER TABLE journal_entries ENABLE ROW LEVEL SECURITY;
ALTER TABLE amem_memories ENABLE ROW LEVEL SECURITY;
ALTER TABLE amem_edges ENABLE ROW LEVEL SECURITY;
ALTER TABLE core_summaries ENABLE ROW LEVEL SECURITY;
ALTER TABLE daily_plans ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_enrollments ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_program_events ENABLE ROW LEVEL SECURITY;

-- 2. Create policies for users to read/write ONLY their own data
-- journal_entries
CREATE POLICY "Users can only access their own journal entries" 
    ON journal_entries FOR ALL USING (auth.uid() = user_id);

-- amem_memories
CREATE POLICY "Users can only access their own memories" 
    ON amem_memories FOR ALL USING (auth.uid() = user_id);

-- amem_edges
CREATE POLICY "Users can only access their own memory edges" 
    ON amem_edges FOR ALL USING (auth.uid() = user_id);

-- core_summaries
CREATE POLICY "Users can only access their own core summaries" 
    ON core_summaries FOR ALL USING (auth.uid() = user_id);

-- daily_plans
CREATE POLICY "Users can only access their own daily plans" 
    ON daily_plans FOR ALL USING (auth.uid() = user_id);

-- user_enrollments
CREATE POLICY "Users can only access their own enrollments" 
    ON user_enrollments FOR ALL USING (auth.uid() = user_id);

-- user_program_events
CREATE POLICY "Users can only access their own events" 
    ON user_program_events FOR ALL USING (auth.uid() = user_id);

-- 3. Library tables (read-only for authenticated users)
ALTER TABLE library_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE programs ENABLE ROW LEVEL SECURITY;
ALTER TABLE program_steps ENABLE ROW LEVEL SECURITY;
ALTER TABLE sources ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Anyone can read library items" ON library_items FOR SELECT USING (true);
CREATE POLICY "Anyone can read programs" ON programs FOR SELECT USING (true);
CREATE POLICY "Anyone can read program steps" ON program_steps FOR SELECT USING (true);
CREATE POLICY "Anyone can read sources" ON sources FOR SELECT USING (true);
