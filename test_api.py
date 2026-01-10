# request_with_timeout.py
import requests
import json

try:
    response = requests.post(
        "http://localhost:8000/process/from-url",
        json={
            "blob_url": "https://lmsvideostore.blob.core.windows.net/course/sample1.mp4",
            "num_questions": 10
        },
        timeout=300  # 5 minutes timeout
    )
    
    print(f" Status Code: {response.status_code}")
    
    # Try to parse as JSON, fallback to text
    try:
        result = response.json()
        print("📋 Response JSON:")
        print(json.dumps(result, indent=2))
    except:
        print(f"📋 Response Text: {response.text}")
        
except requests.exceptions.Timeout:
    print(" Request timed out after 5 minutes")
except requests.exceptions.ConnectionError:
    print(" Could not connect to server. Is it running?")
except Exception as e:
    print(f" Error: {e}")