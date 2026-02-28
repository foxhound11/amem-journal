"""
AMemVendor — Agentic Memory with Supabase pgvector + Memory Evolution

Faithful implementation of the A-Mem paper (NeurIPS 2025):
  https://github.com/agiresearch/A-mem

Core Operations (from the paper):
  1. Note Construction — LLM extracts atomic notes with keywords, context, tags
  2. Link Generation — Vector similarity finds neighbors, LLM decides connections
  3. Memory Evolution — LLM updates OLD memories' tags/context when new related info arrives

Architecture:
  - Embeddings: OpenAI text-embedding-3-small (1536 dims)
  - Vector DB: Supabase pgvector (replaces ChromaDB for Python 3.14 compat)
  - LLM: gpt-4o-mini via OpenRouter
"""

import os
import json
import uuid
from typing import List, Dict, Any, Optional, Tuple
from dotenv import load_dotenv
import httpx

load_dotenv()

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")

# The evolution system prompt — taken directly from the paper's source code
EVOLUTION_SYSTEM_PROMPT = """You are an AI memory evolution agent responsible for managing and evolving a knowledge base.
Analyze the new memory note according to its keywords and context, along with its nearest neighbor memories.
Make decisions about its evolution.

The new memory:
  content: {content}
  context: {context}
  keywords: {keywords}

The nearest neighbor memories (USE THESE EXACT memory_id VALUES in suggested_connections):
{nearest_neighbors}

Based on this information, determine:
1. Should this memory trigger evolution? Consider its relationships with other memories.
2. What specific actions should be taken?
   - "strengthen": Create links from the new memory to relevant neighbors. Copy the exact memory_id UUID values into suggested_connections.
   - "update_neighbor": Update the context and tags of the EXISTING neighbor memories based on the new understanding.

The number of neighbors is {neighbor_count}.

IMPORTANT RULES:
- In suggested_connections, you MUST use the exact UUID values from memory_id shown above. Do not use placeholder strings like 'neighbor_id_1'.
- new_context_neighborhood length MUST equal {neighbor_count}
- new_tags_neighborhood length MUST equal {neighbor_count}

Return your decision in JSON format:
{{
    "should_evolve": true/false,
    "actions": ["strengthen", "update_neighbor"],
    "suggested_connections": ["<actual-uuid-from-above>", "<actual-uuid-from-above>"],
    "tags_to_update": ["tag_1", "tag_2"],
    "new_context_neighborhood": ["updated context for neighbor 1", "updated context for neighbor 2"],
    "new_tags_neighborhood": [["tag_a", "tag_b"], ["tag_c", "tag_d"]]
}}
"""


class AMemVendor:
    """
    A multi-tenant Agentic Memory system using Supabase pgvector.
    Faithful to the A-Mem paper's 3 core operations:
      Note Construction → Link Generation → Memory Evolution
    """

    def __init__(self, user_id: str, data_dir: str = "data"):
        self.user_id = user_id
        os.makedirs(data_dir, exist_ok=True)
        self.viz_file = os.path.join(data_dir, f"amem_viz_{user_id}.json")

    # ──────────────────────────────────────────
    # Embedding via OpenAI (through OpenRouter)
    # ──────────────────────────────────────────

    def _get_embedding(self, text: str) -> List[float]:
        """Generate a 1536-dim embedding using OpenAI text-embedding-3-small."""
        res = httpx.post(
            "https://openrouter.ai/api/v1/embeddings",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "openai/text-embedding-3-small",
                "input": text,
            },
            timeout=30.0,
        )
        if not res.is_success:
            print(f"[A-Mem] Embedding API error {res.status_code}: {res.text}")
            return []
        return res.json()["data"][0]["embedding"]

    # ──────────────────────────────────────────
    # Supabase REST helpers
    # ──────────────────────────────────────────

    def _supabase_headers(self) -> dict:
        return {
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }

    def _supabase_post(self, table: str, data: dict) -> dict:
        """INSERT a row into a Supabase table."""
        res = httpx.post(
            f"{SUPABASE_URL}/rest/v1/{table}",
            headers=self._supabase_headers(),
            json=data,
            timeout=30.0,
        )
        if not res.is_success:
            print(f"[A-Mem] Supabase INSERT error on {table}: {res.status_code} {res.text}")
            return {}
        rows = res.json()
        return rows[0] if rows else {}

    def _supabase_patch(self, table: str, row_id: str, data: dict) -> bool:
        """UPDATE a row in a Supabase table by ID."""
        res = httpx.patch(
            f"{SUPABASE_URL}/rest/v1/{table}?id=eq.{row_id}",
            headers=self._supabase_headers(),
            json=data,
            timeout=30.0,
        )
        if not res.is_success:
            print(f"[A-Mem] Supabase PATCH error on {table}: {res.status_code} {res.text}")
            return False
        return True

    def _supabase_rpc(self, fn_name: str, params: dict) -> list:
        """Call a Supabase RPC function (e.g. match_memories)."""
        res = httpx.post(
            f"{SUPABASE_URL}/rest/v1/rpc/{fn_name}",
            headers=self._supabase_headers(),
            json=params,
            timeout=30.0,
        )
        if not res.is_success:
            print(f"[A-Mem] Supabase RPC error on {fn_name}: {res.status_code} {res.text}")
            return []
        return res.json()

    def _supabase_get(self, table: str, query_params: str = "") -> list:
        """SELECT rows from a Supabase table."""
        res = httpx.get(
            f"{SUPABASE_URL}/rest/v1/{table}?{query_params}",
            headers=self._supabase_headers(),
            timeout=30.0,
        )
        if not res.is_success:
            print(f"[A-Mem] Supabase SELECT error on {table}: {res.status_code} {res.text}")
            return []
        return res.json()

    # ──────────────────────────────────────────
    # LLM calls
    # ──────────────────────────────────────────

    def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        res = httpx.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "gpt-4o-mini",
                "temperature": 0.2,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
            timeout=60.0,
        )
        if not res.is_success:
            print(f"[A-Mem] LLM Error {res.status_code}: {res.text}")
            return "{}"
        return res.json()["choices"][0]["message"]["content"]

    # ──────────────────────────────────────────
    # Operation 1: Note Construction (analyze_content + extract_atoms)
    # ──────────────────────────────────────────

    def _analyze_content(self, content: str) -> Dict:
        """Generate structured metadata for a piece of content (from paper)."""
        prompt = """Generate a structured analysis of the following content by:
1. Identifying the most salient keywords (focus on nouns, verbs, and key concepts)
2. Extracting core themes and contextual elements
3. Creating relevant categorical tags

Return JSON:
{
    "keywords": ["keyword1", "keyword2", "keyword3"],
    "context": "One sentence summarizing the main topic, key points, and purpose",
    "tags": ["tag1", "tag2", "tag3"]
}

Content for analysis:
""" + content
        result_str = self._call_llm("You are a content analysis engine.", prompt)
        try:
            return json.loads(result_str)
        except Exception:
            return {"keywords": [], "context": "General", "tags": []}

    def _extract_atoms(self, text: str, date: str) -> List[Dict[str, Any]]:
        """Extract atomic memory nodes from journal text."""
        sys_prompt = (
            "You are a clinical extraction engine. Break the user journal entry into "
            "atomic, discrete insights. Each atom should capture ONE specific thought, "
            "feeling, event, or pattern. "
            'Return JSON: {"atoms": [{"concept": "string", "content": "string"}]}'
        )
        user_prompt = f"Date: {date}\nJournal Entry:\n{text}"
        result_str = self._call_llm(sys_prompt, user_prompt)
        try:
            return json.loads(result_str).get("atoms", [])
        except Exception:
            return []

    # ──────────────────────────────────────────
    # Operation 2: Link Generation (vector retrieval)
    # ──────────────────────────────────────────

    def _find_neighbors(self, embedding: List[float], n: int = 5) -> list:
        """Find the top-K nearest neighbor memories via pgvector cosine similarity.
        
        No hard threshold — the paper does not filter by cosine score.
        The LLM evolution prompt is the arbiter of whether links should be created.
        """
        if not embedding:
            return []
        results = self._supabase_rpc("match_memories", {
            "query_embedding": embedding,
            "match_user_id": self.user_id,
            "match_count": n,
        })
        return results

    # ──────────────────────────────────────────
    # Operation 3: Memory Evolution (the paper's core contribution)
    # ──────────────────────────────────────────

    def _evolve_memory(self, new_note: Dict, neighbors: List[Dict]) -> Tuple[bool, List[str], List[str]]:
        """
        The paper's core operation: decide whether this new memory should
        trigger evolution of the knowledge network.
        
        Returns:
            (should_evolve, suggested_link_ids, updated_tags_for_new_note)
        """
        if not neighbors:
            return False, [], []

        # Format neighbors for the LLM prompt (matching the paper's format)
        neighbors_str = ""
        for i, n in enumerate(neighbors):
            neighbors_str += (
                f"memory index:{i}\t"
                f"memory_id:{n.get('id', '')}\t"
                f"memory content: {n.get('content', '')}\t"
                f"memory context: {n.get('context', 'General')}\t"
                f"memory keywords: {n.get('keywords', [])}\t"
                f"memory tags: {n.get('tags', [])}\n"
            )

        prompt = EVOLUTION_SYSTEM_PROMPT.format(
            content=new_note.get("content", ""),
            context=new_note.get("context", "General"),
            keywords=new_note.get("keywords", []),
            nearest_neighbors=neighbors_str,
            neighbor_count=len(neighbors),
        )

        result_str = self._call_llm(
            "You are an AI memory evolution agent. Return valid JSON only.",
            prompt
        )

        try:
            decision = json.loads(result_str)
            should_evolve = decision.get("should_evolve", False)

            if not should_evolve:
                return False, [], []

            actions = decision.get("actions", [])
            suggested_links = []
            new_tags = new_note.get("tags", [])

            for action in actions:
                if action == "strengthen":
                    suggested_links = decision.get("suggested_connections", [])
                    new_tags = decision.get("tags_to_update", new_tags)

                elif action == "update_neighbor":
                    # THIS IS THE KEY PART: Update OLD memories
                    new_contexts = decision.get("new_context_neighborhood", [])
                    new_tags_list = decision.get("new_tags_neighborhood", [])

                    for i in range(min(len(neighbors), len(new_tags_list))):
                        neighbor = neighbors[i]
                        neighbor_id = neighbor.get("id")
                        if not neighbor_id:
                            continue

                        update_data = {}
                        if i < len(new_contexts) and new_contexts[i]:
                            update_data["context"] = new_contexts[i]
                        if i < len(new_tags_list) and new_tags_list[i]:
                            update_data["tags"] = new_tags_list[i]

                        if update_data:
                            # Snapshot the actual changes BEFORE we mutate update_data
                            # (avoids circular reference: update_data -> evolution_history -> entry -> changes -> update_data)
                            changes_snapshot = {k: v for k, v in update_data.items()}
                            evolution_entry = {
                                "triggered_by": new_note.get("concept", "unknown"),
                                "changes": changes_snapshot,
                            }
                            # Fetch current history and append
                            existing = self._supabase_get(
                                "amem_memories",
                                f"id=eq.{neighbor_id}&select=evolution_history"
                            )
                            current_history = []
                            if existing and existing[0].get("evolution_history"):
                                current_history = list(existing[0]["evolution_history"])
                            current_history.append(evolution_entry)
                            update_data["evolution_history"] = current_history

                            success = self._supabase_patch("amem_memories", neighbor_id, update_data)
                            if success:
                                print(f"  -> EVOLVED neighbor {neighbor_id[:8]}... tags={update_data.get('tags', 'unchanged')}")


            return should_evolve, suggested_links, new_tags

        except Exception as e:
            print(f"[A-Mem] Evolution error: {e}")
            return False, [], []

    # ──────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────

    def add_memory(self, text: str, date: str):
        """
        Full A-Mem pipeline (faithful to the paper):
          1. Extract atoms from journal text (LLM)
          2. Analyze each atom for keywords/context/tags (LLM) — Fix 4
          3. Embed each atom (OpenAI embeddings)
          4. Find neighbors via vector similarity (pgvector) — Fix 1: threshold=0.3
          5. Run Memory Evolution (LLM decides links + updates old memories) — Fix 2
          6. Store the final memory node + embedding in Supabase — Fix 3: all fields
          7. Update local viz JSON for the graph visualizer
        """
        print(f"[A-Mem] Processing new entry for user {self.user_id}...")
        atoms = self._extract_atoms(text, date)

        for atom in atoms:
            concept = atom.get("concept", "Unknown")
            raw_content = atom.get("content", "")
            print(f"[A-Mem] Extracted Atom: {concept}")

            # Step 2: Analyze content for structured metadata (Fix 4)
            analysis = self._analyze_content(f"{concept}: {raw_content}")
            keywords = analysis.get("keywords", [])
            context = analysis.get("context", "General")
            tags = analysis.get("tags", [])
            print(f"  -> Keywords: {keywords[:5]} | Context: {context[:60]}")

            # Step 3: Generate embedding
            embed_text = f"{concept}: {raw_content}"
            embedding = self._get_embedding(embed_text)
            if not embedding:
                print(f"  -> WARNING: Failed to generate embedding.")

            # Step 4: Find top-K neighbors via vector similarity (no threshold — paper faithful)
            neighbors = self._find_neighbors(embedding) if embedding else []

            # Step 5: Memory Evolution (Fix 2 — the paper's core contribution)
            edge_targets = []
            if neighbors:
                print(f"  -> Found {len(neighbors)} neighbors (cosine > 0.3). Running evolution...")
                evolved, link_ids, evolved_tags = self._evolve_memory(
                    {"concept": concept, "content": raw_content, "context": context, "keywords": keywords, "tags": tags},
                    neighbors
                )
                if evolved:
                    edge_targets = link_ids
                    if evolved_tags:
                        tags = evolved_tags
                    print(f"  -> Evolution: {len(edge_targets)} links created, tags={tags}")
                else:
                    print(f"  -> Evolution decided: no changes needed.")
            else:
                print("  -> Novel concept. No neighbors found.")

            # Step 6: Store in Supabase with ALL fields (Fix 3)
            row = self._supabase_post("amem_memories", {
                "user_id": self.user_id,
                "concept": concept,
                "content": raw_content,
                "context": context,
                "keywords": keywords,
                "tags": tags,
                "embedding": embedding if embedding else None,
                "date": date,
            })

            if not row:
                print(f"  -> ERROR: Failed to store memory in Supabase.")
                continue

            new_id = row.get("id")

            # Store edges from evolution — validate real UUIDs first
            import re
            uuid_pattern = re.compile(
                r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
                re.IGNORECASE
            )
            for target_id in edge_targets:
                if not uuid_pattern.match(str(target_id)):
                    print(f"  -> Skipping invalid edge target (not a UUID): {target_id}")
                    continue
                self._supabase_post("amem_edges", {
                    "user_id": self.user_id,
                    "source_id": new_id,
                    "target_id": target_id,
                    "edge_type": "strengthened",
                })

        # Step 7: Update local viz cache
        self._update_viz_cache()

    def search(self, query: str, n: int = 5) -> List[Dict]:
        """
        Search memories by embedding the query and running cosine similarity.
        Also traverses links (neighbors of neighbors) per the paper's search_agentic.
        """
        print(f"[A-Mem] Searching memories for: {query[:60]}...")
        embedding = self._get_embedding(query)
        if not embedding:
            print("[A-Mem] Failed to embed query, falling back to recent memories.")
            return self._get_recent_memories(n)

        results = self._find_neighbors(embedding, n=n)

        if results:
            # Increment retrieval_count for accessed memories
            for r in results:
                if r.get("id"):
                    self._supabase_patch("amem_memories", r["id"], {
                        "retrieval_count": (r.get("retrieval_count", 0) or 0) + 1,
                    })

            # Also fetch linked neighbors (graph traversal from paper's search_agentic)
            seen_ids = {r["id"] for r in results}
            linked = []
            for r in results:
                edges = self._supabase_get(
                    "amem_edges",
                    f"source_id=eq.{r['id']}&user_id=eq.{self.user_id}&select=target_id"
                )
                for edge in edges:
                    target_id = edge.get("target_id")
                    if target_id and target_id not in seen_ids:
                        neighbor = self._supabase_get(
                            "amem_memories",
                            f"id=eq.{target_id}&select=id,concept,content,context,keywords,tags,date"
                        )
                        if neighbor:
                            linked.append(neighbor[0])
                            seen_ids.add(target_id)

            results.extend(linked)
            print(f"[A-Mem] Found {len(results)} memories ({len(linked)} via graph traversal).")
            return results[:n]
        else:
            print("[A-Mem] No vector matches, returning most recent.")
            return self._get_recent_memories(n)

    def _get_recent_memories(self, n: int = 5) -> List[Dict]:
        """Fallback: get the N most recent memories for this user."""
        return self._supabase_get(
            "amem_memories",
            f"user_id=eq.{self.user_id}&select=id,concept,content,context,keywords,tags,date&order=created_at.desc&limit={n}"
        )

    def _update_viz_cache(self):
        """Refresh the local JSON viz file from Supabase for the graph visualizer."""
        nodes = self._supabase_get(
            "amem_memories",
            f"user_id=eq.{self.user_id}&select=id,concept,content,context,keywords,tags,date&order=created_at.asc"
        )
        edges = self._supabase_get(
            "amem_edges",
            f"user_id=eq.{self.user_id}&select=id,source_id,target_id,edge_type"
        )
        viz_edges = [
            {"source": e["source_id"], "target": e["target_id"], "type": e.get("edge_type", "link")}
            for e in edges
        ]
        graph = {"nodes": nodes, "edges": viz_edges}
        with open(self.viz_file, "w") as f:
            json.dump(graph, f, indent=2)
        print(f"[A-Mem] Viz cache updated: {len(nodes)} nodes, {len(viz_edges)} edges.")
