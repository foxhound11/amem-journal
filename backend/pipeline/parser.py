import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup
import re

def parse_epub(file_path: str):
    book = epub.read_epub(file_path)
    chapters = []
    
    for item in book.get_items():
        if item.get_type() == ebooklib.ITEM_DOCUMENT:
            soup = BeautifulSoup(item.get_body_content(), 'html.parser')
            # remove scripts and styles
            for script in soup(["script", "style"]):
                script.extract()
                
            text = soup.get_text(separator='\n')
            # Basic cleanup of excessive newlines
            text = re.sub(r'\n+', '\n', text).strip()
            
            if text:
                chapters.append({
                    'id': item.get_id(),
                    'title': item.get_name(),
                    'content': text
                })
                
    return chapters

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        chapters = parse_epub(sys.argv[1])
        print(f"Found {len(chapters)} chapters/sections.")
        for i, ch in enumerate(chapters[:5]):
            print(f"--- Chapter {i+1}: {ch['title']} (Length: {len(ch['content'])}) ---")
            print(ch['content'][:200] + "...\n")
