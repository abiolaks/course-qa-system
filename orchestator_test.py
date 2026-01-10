# minimal_test.py
"""
Minimal test - just paste your blob URL here
"""
import os
from urllib.parse import urlparse, unquote

# Your Azure connection string (replace with yours)
CONNECTION_STRING = "DefaultEndpointsProtocol=https;AccountName=lmsvideostore;AccountKey=s5Zuy6pPkxemGTv5Hp5xsZ/F6jFdLYfJ1LU5SCzNiypqYwxrzO1XOqAvpJw+yrppLd36GPYfVkPq+AStSF++ow==;EndpointSuffix=core.windows.net"

# Your blob URL (replace with yours)
BLOB_URL = "https://lmsvideostore.blob.core.windows.net/course/sample1.mp4"

def parse_url(url):
    """Parse blob URL"""
    parsed = urlparse(url)
    path = parsed.path.lstrip('/')
    parts = path.split('/')
    return parts[0], '/'.join(parts[1:])

def main():
    print("⚡ Minimal orchestrator test")
    
    try:
        # Parse URL
        container, filename = parse_url(BLOB_URL)
        print(f"Container: {container}")
        print(f"Filename: {filename}")
        
        # Import and run
        from orchestrator import CourseQAOrchestrator
        orchestrator = CourseQAOrchestrator(CONNECTION_STRING)
        
        print("\n🚀 Running pipeline...")
        result = orchestrator.process_course(container, filename, num_questions=2)
        
        print(f"\n✅ Success!")
        print(f"Transcript: {result['transcript_length']} chars")
        print(f"Questions: {result['questions_generated']}")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()