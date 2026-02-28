import os
import json
import httpx
from dotenv import load_dotenv
from engine.amem import AMemVendor

load_dotenv()

url = os.environ.get("SUPABASE_URL", "").rstrip("/")
key = os.environ.get("SUPABASE_KEY", "")
openrouter_key = os.environ.get("OPENROUTER_API_KEY")

supabase_headers = {
    "apikey": key,
    "Authorization": f"Bearer {key}",
    "Content-Type": "application/json"
}

def call_llm(system_prompt: str, user_prompt: str) -> str:
    res = httpx.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {openrouter_key}",
            "Content-Type": "application/json"
        },
        json={
            "model": "gpt-4o-mini",
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
        },
        timeout=60.0
    )
    if not res.is_success:
        print(f"LLM Error {res.status_code}: {res.text}")
        return "{}"
    return res.json()["choices"][0]["message"]["content"]

def pass_a_intake(journal_text: str) -> dict:
    """Analyze the entry for themes and distress."""
    sys_prompt = "Analyze the user's journal entry. Extract clinical themes, a distress level 1-5, and engagement status (highly_engaged, stuck, resistant). Return JSON: {\"themes\": [\"strings\"], \"distress_level\": int, \"engagement_status\": \"string\"}"
    output = call_llm(sys_prompt, f"Entry: {journal_text}")
    try:
        return json.loads(output)
    except:
        return {"themes": [], "distress_level": 3, "engagement_status": "stuck"}

def pass_c_core_summary(user_id: str, new_themes: list, amem_context: list) -> dict:
    """Patch the persistent slots of the user's core summary."""
    sys_prompt = "You manage the user's Core Summary slots. Merge these new themes and AMem context into a concise summary. Return JSON: {\"background\": \"string\", \"recurring_themes\": [\"string\"], \"recent_trend\": \"string\"}"
    user_prompt = f"New Themes: {new_themes}\nAMem Context: {amem_context}"
    output = call_llm(sys_prompt, user_prompt)
    try:
        return json.loads(output)
    except:
        return {"background": "", "recurring_themes": new_themes, "recent_trend": ""}

def pass_e_planner(core_summary: dict, library_options: list, engagement: str) -> dict:
    """Select the exact exercise for tomorrow."""
    sys_prompt = "You are the Therapy Engine. You have a core summary and 3 possible CBT exercises from the library. Pick one that addresses the user's current needs. Write an intro message. Return JSON: {\"selected_title\": \"string\", \"intro_message\": \"string\"}"
    lib_str = "\n".join([o['title'] for o in library_options])
    user_prompt = f"Summary: {json.dumps(core_summary)}\nEngagement: {engagement}\nLibrary Options:\n{lib_str}"
    output = call_llm(sys_prompt, user_prompt)
    try:
        return json.loads(output)
    except:
        return {"selected_title": "", "intro_message": "Let's continue."}

def process_journal_entry(user_id: str, date: str, journal_text: str):
    print(f"--- Starting Daily Engine for {user_id} on {date} ---")
    
    # 1. Pass A: Intake
    print("Run Pass A (Intake Analysis)...")
    intake = pass_a_intake(journal_text)
    print(f"  Themes: {intake['themes']} | Distress: {intake['distress_level']}")
    
    # 2. Pass B: A-Mem Update
    print("Run Pass B (A-Mem Integration)...")
    amem = AMemVendor(user_id=user_id)
    amem.add_memory(text=journal_text, date=date)
    
    # Optional: search A-Mem for context related to themes
    amem_context = []
    if intake["themes"]:
        top_theme = intake["themes"][0]
        results = amem.search(top_theme, n=2)
        amem_context = [r['content'] for r in results]
    
    # 3. Pass C: Core Summary Update
    print("Run Pass C (Core Summary Patching)...")
    new_summary = pass_c_core_summary(user_id, intake["themes"], amem_context)
    print(f"  Recent Trend: {new_summary.get('recent_trend')}")
    
    # 4. Pass D: Candidate Retrieval
    print("Run Pass D (Candidate Retrieval from Library)...")
    # For now, pick 3 random ones to simulate vector search
    res = httpx.get(
        f"{url}/rest/v1/library_items?type=eq.exercise&select=title,id&limit=3",
        headers=supabase_headers
    )
    options = res.json() if res.is_success else []
    print(f"  Retrieved {len(options)} options from Supabase.")
    
    # 5. Pass E: Planner Selection
    print("Run Pass E (Planner Selection)...")
    plan = pass_e_planner(new_summary, options, intake["engagement_status"])
    print(f"\n=> Tomorrow's Plan:\nTitle: {plan.get('selected_title')}\nIntro: {plan.get('intro_message')}")
    print("--- Done ---")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        text = " ".join(sys.argv[1:])
        process_journal_entry("00000000-0000-0000-0000-000000000001", "2026-02-28", text)
    else:
        print("Provide a sample journal entry string as an argument.")
