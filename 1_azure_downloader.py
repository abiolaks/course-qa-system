# 1_azure_downloader.py
"""
Simple service to download files from Azure Blob Storage
"""
import os
from azure.storage.blob import BlobServiceClient
from azure.core.exceptions import ResourceNotFoundError, HttpResponseError
import tempfile
import logging
from dotenv import load_dotenv
import mimetypes

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

class AzureDownloader:
    def __init__(self, connection_string: str = None):
        """Connect to Azure using connection string"""
        if connection_string is None:
            connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
        
        if not connection_string:
            raise ValueError("Azure connection string not provided. Set AZURE_STORAGE_CONNECTION_STRING in .env file")
        
        try:
            self.client = BlobServiceClient.from_connection_string(connection_string)
            logger.info(" Successfully connected to Azure Blob Storage")
        except Exception as e:
            logger.error(f" Failed to connect to Azure: {str(e)}")
            raise
    
    def list_blobs(self, container: str) -> list:
        """List all blobs in a container"""
        try:
            container_client = self.client.get_container_client(container)
            blobs = list(container_client.list_blobs())
            logger.info(f" Found {len(blobs)} blobs in container '{container}'")
            return blobs
        except ResourceNotFoundError:
            logger.error(f" Container '{container}' not found")
            return []
        except Exception as e:
            logger.error(f" Error listing blobs: {str(e)}")
            return []
    
    def download_to_temp(self, container: str, filename: str) -> str:
        """Download file to temporary location"""
        try:
            # Get the blob
            container_client = self.client.get_container_client(container)
            blob_client = container_client.get_blob_client(filename)
            
            # Check if blob exists
            try:
                properties = blob_client.get_blob_properties()
                logger.info(f"📥 Downloading: {filename} ({self._format_size(properties.size)})")
            except ResourceNotFoundError:
                logger.error(f" File '{filename}' not found in container '{container}'")
                raise FileNotFoundError(f"File '{filename}' not found in container '{container}'")
            
            # Get file extension from content type or filename
            content_type = properties.content_settings.content_type
            suffix = self._get_file_extension(filename, content_type)
            
            # Create temp file with proper extension
            temp_file = tempfile.NamedTemporaryFile(
                delete=False, 
                suffix=suffix,
                prefix="azure_download_"
            )
            
            # Download with progress tracking
            logger.info(f" Downloading to: {temp_file.name}")
            
            with open(temp_file.name, "wb") as file:
                stream = blob_client.download_blob()
                # Read in chunks for large files
                chunk_size = 4 * 1024 * 1024  # 4MB chunks
                downloaded = 0
                
                for chunk in stream.chunks(chunk_size):
                    file.write(chunk)
                    downloaded += len(chunk)
                    
                    # Log progress for large files
                    if properties.size > 10 * 1024 * 1024:  # Only log for files > 10MB
                        progress = (downloaded / properties.size) * 100
                        if int(progress) % 25 == 0:  # Log every 25%
                            logger.info(f" Download progress: {progress:.1f}%")
            
            logger.info(f" Successfully downloaded {filename} ({self._format_size(downloadloaded)})")
            logger.info(f" Saved to: {temp_file.name}")
            
            return temp_file.name
            
        except Exception as e:
            logger.error(f" Download failed: {str(e)}")
            # Clean up temp file if it was created
            if 'temp_file' in locals() and os.path.exists(temp_file.name):
                os.remove(temp_file.name)
            raise
    
    def download_and_save(self, container: str, filename: str, local_path: str = None) -> str:
        """Download file to specific local path"""
        if local_path is None:
            local_path = f"./downloads/{filename}"
        
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        
        try:
            container_client = self.client.get_container_client(container)
            blob_client = container_client.get_blob_client(filename)
            
            logger.info(f" Downloading {filename} to {local_path}")
            
            with open(local_path, "wb") as file:
                stream = blob_client.download_blob()
                file.write(stream.readall())
            
            logger.info(f" Saved to: {local_path}")
            return local_path
            
        except Exception as e:
            logger.error(f" Download failed: {str(e)}")
            raise
    
    def _get_file_extension(self, filename: str, content_type: str = None) -> str:
        """Get appropriate file extension"""
        # First try filename
        _, ext = os.path.splitext(filename)
        if ext:
            return ext
        
        # Then try content type
        if content_type:
            ext = mimetypes.guess_extension(content_type)
            if ext:
                return ext
        
        # Default to .tmp
        return '.tmp'
    
    def _format_size(self, size_bytes: int) -> str:
        """Format file size in human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
    
    def test_connection(self) -> bool:
        """Test if connection to Azure is working"""
        try:
            # Try to list containers (small operation)
            list(self.client.list_containers(max_results=1))
            logger.info(" Azure connection test successful")
            return True
        except Exception as e:
            logger.error(f" Azure connection test failed: {str(e)}")
            return False

