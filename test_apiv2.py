# test_api_v2.py
import requests
import json
import time

BASE_URL = "http://localhost:8000"

def test_process_with_azure():
    """Test processing with Azure storage"""
    print(" Testing process with Azure storage")
    
    payload = {
        "blob_url": "https://coursevideostore.blob.core.windows.net/course/What is a Vector Database_ Powering Semantic Search & AI Applications (1).mp4",
        "num_questions": 5,
        "save_to_azure": True,
        "output_dir": "local_output"
    }
    
    try:
        # Start the job
        response = requests.post(f"{BASE_URL}/process", json=payload)
        
        if response.status_code == 200:
            data = response.json()
            job_id = data["job_id"]
            print(f" Job started: {job_id}")
            print(f"   Status: {data['status']}")
            print(f"   Save to Azure: {data['save_to_azure']}")
            
            # Poll for completion
            print(" Waiting for job to complete...")
            for _ in range(30):  # Wait up to 5 minutes
                time.sleep(10)
                
                status_response = requests.get(f"{BASE_URL}/jobs/{job_id}")
                status_data = status_response.json()
                
                if status_data["status"] == "completed":
                    print(" Job completed!")
                    
                    # Get results
                    results_response = requests.get(f"{BASE_URL}/jobs/{job_id}/results")
                    results = results_response.json()
                    
                    print(f"\n Results:")
                    print(f"   Filename: {results['filename']}")
                    print(f"   Transcript length: {results['transcript_length']}")
                    print(f"   Questions generated: {results['questions_generated']}")
                    print(f"   Saved to Azure: {results['saved_to_azure']}")
                    
                    print(f"\n Output files:")
                    for location, files in results['output_files'].items():
                        print(f"   {location.upper()}:")
                        for file_type, path in files.items():
                            print(f"     • {file_type}: {path}")
                    
                    return results
                    
                elif status_data["status"] == "failed":
                    print(f" Job failed: {status_data.get('error')}")
                    return None
                    
                print(f"   Still processing...")
                
            print(" Job timed out")
            return None
            
        else:
            print(f" Failed to start job: {response.status_code}")
            print(f"   {response.text}")
            return None
            
    except Exception as e:
        print(f" Error: {e}")
        return None


if __name__ == "__main__":
    # Test health first
    try:
        health = requests.get(f"{BASE_URL}/health").json()
        print(f" Health: {health['status']}")
        print(f"   Azure configured: {health['azure_configured']}")
    except:
        print(" Server not running")
        print("   Start with: uvicorn main:app --reload")
        exit(1)
    
    # Run the test
    test_process_with_azure()