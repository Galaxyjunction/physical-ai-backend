"""
Script to ingest textbook content into the RAG system
"""

import os
import re
import requests
from pathlib import Path
from typing import List, Dict

# Configuration
API_URL = "http://localhost:8000"
DOCS_PATH = "../my-book/docs"  # Path to your Docusaurus docs folder
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

def read_markdown_file(file_path: str) -> str:
    """Read content from a markdown file"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()

def extract_metadata(content: str, file_path: str) -> Dict:
    """Extract metadata from markdown content"""
    metadata = {
        "file_path": file_path,
        "source": "textbook"
    }
    
    # Extract title from first heading
    title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
    if title_match:
        metadata["title"] = title_match.group(1)
    
    return metadata

def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    """Split text into overlapping chunks"""
    chunks = []
    start = 0
    text_length = len(text)
    
    while start < text_length:
        end = start + chunk_size
        
        if end < text_length:
            # Try to find a good breaking point
            break_point = text.rfind('\n\n', start, end)
            if break_point != -1 and break_point > start + chunk_size // 2:
                end = break_point
            else:
                break_point = text.rfind('\n', start, end)
                if break_point != -1 and break_point > start + chunk_size // 2:
                    end = break_point
        
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        
        start = end - overlap
    
    return chunks

def process_markdown_file(file_path: str) -> List[Dict]:
    """Process a single markdown file into chunks"""
    content = read_markdown_file(file_path)
    metadata = extract_metadata(content, file_path)
    chunks = chunk_text(content)
    
    processed_chunks = []
    for i, chunk in enumerate(chunks):
        chunk_metadata = metadata.copy()
        chunk_metadata["chunk_index"] = i
        chunk_metadata["total_chunks"] = len(chunks)
        
        processed_chunks.append({
            "content": chunk,
            "metadata": chunk_metadata
        })
    
    return processed_chunks

def find_all_markdown_files(docs_path: str) -> List[str]:
    """Find all markdown files in the docs directory"""
    markdown_files = []
    docs_path = Path(docs_path)
    
    if not docs_path.exists():
        print(f"❌ Docs path not found: {docs_path}")
        print(f"   Current directory: {Path.cwd()}")
        print(f"   Please update DOCS_PATH in this script")
        return []
    
    for file in docs_path.rglob('*.md'):
        markdown_files.append(str(file))
    for file in docs_path.rglob('*.mdx'):
        markdown_files.append(str(file))
    
    return markdown_files

def ingest_documents(chunks: List[Dict]) -> Dict:
    """Send chunks to the API for ingestion"""
    response = requests.post(
        f"{API_URL}/ingest",
        json=chunks,
        timeout=60
    )
    response.raise_for_status()
    return response.json()

def main():
    print("🚀 Starting textbook content ingestion...")
    print(f"   API URL: {API_URL}")
    print(f"   Docs path: {DOCS_PATH}")
    print()
    
    # Check if API is running
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        response.raise_for_status()
        print("✅ API is running")
    except Exception as e:
        print(f"❌ API is not accessible: {e}")
        print("\n📖 Please start the backend first:")
        print("   1. Open terminal in D:\\ai-project\\backend")
        print("   2. Activate venv: .\\venv\\Scripts\\Activate.ps1")
        print("   3. Run: python main.py")
        print("   4. Then run this script again")
        return
    
    # Find all markdown files
    markdown_files = find_all_markdown_files(DOCS_PATH)
    
    if not markdown_files:
        print(f"❌ No markdown files found in {DOCS_PATH}")
        print(f"\n📖 Please check the DOCS_PATH in this script")
        return
    
    print(f"📄 Found {len(markdown_files)} markdown files\n")
    
    # Process all files
    all_chunks = []
    for file_path in markdown_files:
        try:
            print(f"Processing: {os.path.basename(file_path)}")
            chunks = process_markdown_file(file_path)
            all_chunks.extend(chunks)
            print(f"  ✓ Created {len(chunks)} chunks")
        except Exception as e:
            print(f"  ✗ Error: {e}")
    
    print(f"\n📦 Total chunks to ingest: {len(all_chunks)}\n")
    
    if not all_chunks:
        print("❌ No chunks to ingest")
        return
    
    # Ingest in batches
    batch_size = 50
    for i in range(0, len(all_chunks), batch_size):
        batch = all_chunks[i:i + batch_size]
        batch_num = i // batch_size + 1
        total_batches = (len(all_chunks) + batch_size - 1) // batch_size
        
        try:
            print(f"Ingesting batch {batch_num}/{total_batches}...", end=" ")
            result = ingest_documents(batch)
            print(f"✅ {result['count']} chunks (Total: {result['total_documents']})")
        except Exception as e:
            print(f"❌ Error: {e}")
    
    # Get final stats
    try:
        response = requests.get(f"{API_URL}/stats")
        stats = response.json()
        print(f"\n📊 Final Statistics:")
        print(f"   Total documents: {stats['total_documents']}")
        print(f"   Status: {stats['status']}")
    except Exception as e:
        print(f"Could not retrieve stats: {e}")
    
    print("\n✨ Ingestion complete!")
    print("\n📖 Next steps:")
    print("   1. Open your Docusaurus site (npm start)")
    print("   2. Click the chatbot button (💬)")
    print("   3. Ask questions about your content!")

if __name__ == "__main__":
    main()