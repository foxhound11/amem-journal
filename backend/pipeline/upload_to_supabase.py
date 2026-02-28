import os
import json
import glob
import httpx
from dotenv import load_dotenv

load_dotenv()

url = os.environ.get("SUPABASE_URL", "").rstrip("/")
key = os.environ.get("SUPABASE_KEY", "")

if not url or not key:
    print("Missing SUPABASE_URL or SUPABASE_KEY in .env")
    exit(1)

headers = {
    "apikey": key,
    "Authorization": f"Bearer {key}",
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}

def main():
    print("Checking for existing Source...")
    # 1. Query existing source
    res = httpx.get(
        f"{url}/rest/v1/sources?title=eq.Retrain Your Brain: CBT in 7 Weeks&select=id",
        headers=headers
    )
    
    if res.is_error:
        print(f"Error querying sources: {res.text}")
        return

    data = res.json()
    if data and len(data) > 0:
        source_id = data[0]['id']
        print(f"Found existing source: {source_id}")
    else:
        print("Inserting new Source...")
        res = httpx.post(
            f"{url}/rest/v1/sources",
            headers=headers,
            json={
                "title": "Retrain Your Brain: CBT in 7 Weeks",
                "author": "Seth J. Gillihan",
                "format_type": "epub",
                "ingestion_status": "completed"
            }
        )
        if res.is_error:
            print(f"Error inserting source: {res.text}")
            return
        source_id = res.json()[0]['id']
        print(f"Created new source: {source_id}")

    json_files = glob.glob(os.path.join("data", "extracted_items", "*.json"))
    print(f"Found {len(json_files)} extracted items to upload.")
    
    success_count = 0
    
    for filepath in json_files:
        filename = os.path.basename(filepath)
        item_type = "concept" if filename.startswith("concept") else "exercise"
        
        with open(filepath, "r", encoding="utf-8") as f:
            item_data = json.load(f)
            
        title = item_data.get("title", f"Untitled {item_type}")
        content_text = item_data.get("definition") or item_data.get("objective") or json.dumps(item_data)
        
        insert_payload = {
            "source_id": source_id,
            "type": item_type,
            "title": title,
            "content": content_text,
            "structured_content": item_data,
            "human_reviewed": True
        }
        
        try:
            res = httpx.post(
                f"{url}/rest/v1/library_items",
                headers=headers,
                json=insert_payload
            )
            if res.is_success:
                print(f"  [OK] Uploaded {item_type}: {title}")
                success_count += 1
            else:
                print(f"  [ERROR] Failed to upload {title}: {res.status_code} {res.text}")
        except Exception as e:
            print(f"  [ERROR] Failed to upload {title} (Exception): {e}")

    print(f"\nUpload complete! Successfully inserted {success_count}/{len(json_files)} items.")

if __name__ == "__main__":
    main()
