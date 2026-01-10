# 1_azure_downloader.py
"""
Simple service to download files from Azure Blob Storage
"""
import os
from azure.storage.blob import BlobServiceClient
import tempfile
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class AzureDownloader:
    def __init__(self, connection_string: str):
        """Connect to Azure using connection string"""
        
        self.client = BlobServiceClient.from_connection_string(connection_string)
    
    def download_to_temp(self, container: str, filename: str) -> str:
        """Download file to temporary location"""
        # Get the blob
        container_client = self.client.get_container_client(container)
        blob_client = container_client.get_blob_client(filename)
        
        # Create temp file
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(filename)[1])
        
        # Download
        with open(temp_file.name, "wb") as file:
            stream = blob_client.download_blob()
            file.write(stream.readall())
        
        print(f" Downloaded {filename} to {temp_file.name}")
        return temp_file.name

# Test it immediately
if __name__ == "__main__":
    # Quick test - replace with your Azure credentials
    #connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
    connection_string = "DefaultEndpointsProtocol=https;AccountName=lmsvideostore;AccountKey=s5Zuy6pPkxemGTv5Hp5xsZ/F6jFdLYfJ1LU5SCzNiypqYwxrzO1XOqAvpJw+yrppLd36GPYfVkPq+AStSF++ow==;EndpointSuffix=core.windows.net"

    downloader = AzureDownloader(connection_string)
    
    # List what's in your container to verify
    container_client = downloader.client.get_container_client("course")
    print("Files in container:")
    for blob in container_client.list_blobs():
        print(f" - {blob.name}")