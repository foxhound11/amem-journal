import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

from pipeline.parser import parse_epub
from pipeline.llm_extract import detect_boundaries, extract_concept, extract_exercise

import uuid

# Temporary mock for Supabase insertion until auth is wired
def save_to_db(item_type, item_data):
    print(f"\n[DB SAVE] Type: {item_type}")
    
    output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "extracted_items")
    os.makedirs(output_dir, exist_ok=True)
    
    file_id = str(uuid.uuid4())[:8]
    filename = f"{item_type}_{file_id}.json"
    file_path = os.path.join(output_dir, filename)
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(item_data.model_dump_json(indent=2))
        
    print(f"[SAVED] Wrote {file_path}")

async def main(file_path: str):
    print(f"Reading EPUB: {file_path}")
    chapters = parse_epub(file_path)
    print(f"Parsed {len(chapters)} chapters.")
    
    # Process all 7 weekly programmatic chapters
    for ch in chapters:
        if 'week' not in ch['title'].lower():
            continue
            
        print(f"\nProcessing Program Chapter: {ch['title']} (Length: {len(ch['content'])})")
        print("Detecting Boundaries (Pass 1)...")
        
        try:
            boundaries = detect_boundaries(ch['content'])
            print(f"Found {len(boundaries.items)} items in chapter.")
            
            for item in boundaries.items:
                print(f"  -> Extracting {item.type}: {item.summary}")
                
                chunk_text = item.extracted_text_chunk
                
                print("  Running Pass 2 Extraction...")
                if item.type == 'concept':
                    card = extract_concept(chunk_text, item.summary)
                    save_to_db('concept', card)
                elif item.type == 'exercise':
                    card = extract_exercise(chunk_text, item.summary)
                    save_to_db('exercise', card)
                else:
                    print(f"  [INFO] Skipping {item.type}")
                    
        except Exception as e:
            print(f"Error processing chapter: {e}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        asyncio.run(main(sys.argv[1]))
    else:
        print("Usage: python cli.py <path_to_epub>")
