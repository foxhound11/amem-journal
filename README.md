# A-Mem Journal: Agentic Memory for Journaling Apps

A research playground for **A-Mem** — an agentic memory system for LLM agents inspired by the [Zettelkasten method](https://en.wikipedia.org/wiki/Zettelkasten). Built on top of a journaling app that lets you either journal freely **or** load in any book/workbook to generate structured journaling questions from it.

The core idea: instead of stuffing your entire journal history into an LLM context window, A-Mem maintains a **living semantic knowledge graph** of atomic memories that evolves over time — with links forming between related entries as new information arrives.

---

## What this demonstrates

- **Atomic note extraction** — each journal entry is broken into discrete atomic insights, not stored as a blob
- **Vector similarity retrieval** — powered by [pgvector](https://github.com/pgvector/pgvector) on Supabase
- **Memory evolution** — when a new memory is added, old related memories have their tags and context updated by an LLM (the paper's core contribution)
- **Interactive graph visualiser** — watch the semantic network of your memory graph grow in real-time via a React force-directed graph
- **Golden timeline simulator** — run multi-day journal simulations to test how A-Mem adapts over time

---

## Architecture

```
frontend/          → Next.js app (journaling UI + /admin/amem graph visualiser)
backend/
  engine/
    amem.py        → A-Mem core: embedding, evolution, Supabase pgvector storage
    daily_worker.py → 5-pass LLM pipeline (Intake → Memory → Summary → Retrieval → Planner)
  pipeline/
    parser.py      → Parse any EPUB/PDF workbook into chapters
    llm_extract.py → Extract structured exercises/concepts via LLM
    prompts.py     → Extraction prompts (bring your own book)
  simulate_timeline.py → CLI simulator for golden timeline testing
  timelines/       → Example JSON personas for simulation
  supabase/
    migrations/    → SQL schema + pgvector setup
```

---

## Tech stack

| Layer | Tech |
|-------|------|
| Frontend | Next.js 14, React, `react-force-graph-2d` |
| Backend | Python 3.14, httpx |
| LLM | OpenRouter (gpt-4o-mini for reasoning, text-embedding-3-small for embeddings) |
| Vector DB | Supabase pgvector |
| Database | Supabase (Postgres) |

---

## Getting started

### 1. Clone and install

```bash
git clone https://github.com/YOUR_USERNAME/amem-journal.git
cd amem-journal

# Backend
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install httpx python-dotenv

# Frontend
cd ../frontend
npm install
```

### 2. Set up Supabase

1. Create a [Supabase](https://supabase.com) project
2. Enable the `vector` extension in the SQL Editor: `CREATE EXTENSION IF NOT EXISTS vector;`
3. Run the migrations in order from `backend/supabase/migrations/`

### 3. Configure environment

```
cp backend/.env.example backend/.env
```

Fill in:
```
OPENROUTER_API_KEY=your_key
SUPABASE_URL=https://yourproject.supabase.co
SUPABASE_KEY=your_anon_key
```

### 4. (Optional) Ingest a workbook

Grab any EPUB book or workbook you own and point the extractor at it:

```bash
cd backend
python -m pipeline.cli path/to/yourbook.epub
```

The pipeline will extract structured exercises from the book's chapters and load them into your Supabase library as journaling questions.

Or just skip this entirely and journal freely — the A-Mem memory network still works.

### 5. Run the simulation

```bash
cd backend
python simulate_timeline.py timelines/habit_builder.json
```

Watch A-Mem form a semantic knowledge graph in real time. Then open the visualiser:

```bash
cd frontend
npm run dev
# Go to http://localhost:3000/admin/amem
```

---

## The A-Mem Paper

This project implements [A-MEM: Agentic Memory for LLM Agents](https://arxiv.org/pdf/2502.12110).

Key operations from the paper:
1. **Note Construction** — LLM extracts atomic notes with keywords, context, and tags
2. **Link Generation** — Vector similarity finds top-K neighbors, LLM decides connections
3. **Memory Evolution** — New memories trigger updates to *existing* old memories' context and tags

The paper's reference implementation uses ChromaDB. This repo replaces it with Supabase pgvector for easier deployment and multi-tenant support.

---

## Graph Visualiser

Navigate to `/admin/amem` after running a simulation to see the live graph:

- **Nodes** = atomic memories extracted from journal entries
- **Edges** = semantic links created by the evolution LLM
- Click a node to inspect its content, keywords, and evolution history

---

## Contributing

PRs welcome. If you're experimenting with different LLM backends, embedding models, or evolution strategies, open an issue.

---

## License

MIT
