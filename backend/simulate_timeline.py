import os
import json
import time
from datetime import datetime, timedelta
import argparse
from engine.daily_worker import process_journal_entry

def load_timeline(filepath: str) -> dict:
    with open(filepath, 'r') as f:
        return json.load(f)

def run_simulation(timeline_file: str, user_id: str):
    print(f"==================================================")
    print(f" GOLDEN TIMELINE SIMULATOR: {user_id}")
    print(f" Loading persona: {timeline_file}")
    print(f"==================================================\n")
    
    timeline = load_timeline(timeline_file)
    days = timeline.get("days", [])
    
    start_date = datetime.strptime("2026-03-01", "%Y-%m-%d")
    
    # Clean old Viz file for isolation
    viz_path = os.path.join(os.getcwd(), 'data', f'amem_viz_{user_id}.json')
    if os.path.exists(viz_path):
        os.remove(viz_path)
        print("-> Purged old A-Mem network state for pure simulation run.")
    
    for idx, day_entry in enumerate(days):
        current_date = start_date + timedelta(days=idx)
        date_str = current_date.strftime("%Y-%m-%d")
        
        print(f"\n--------------------------------------------------")
        print(f" SIMULATION DAY {idx + 1}: {date_str}")
        print(f" JOURNAL INPUT: {day_entry}")
        print(f"--------------------------------------------------\n")
        
        # We process it through the exact same real-world pipeline
        process_journal_entry(user_id=user_id, date=date_str, journal_text=day_entry)
        
        # Sleep slightly to avoid overwhelming rate limits on the LLM
        time.sleep(2)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Simulate a massive multi-day journal sequence through the A-Mem Brain.")
    parser.add_argument("file", help="Path to the JSON timeline file (e.g., timelines/resistant_user.json)")
    parser.add_argument("--user", default="00000000-0000-0000-0000-000000000001", help="UUID for the simulated user")
    
    args = parser.parse_args()
    run_simulation(args.file, args.user)
