# orchestrator.py
"""
Minimal orchestrator with Azure Blob Storage output support
"""
import os
import json
from pathlib import Path
from datetime import datetime
from typing import Optional

# Services
from azure_downloader_1 import AzureDownloader
from audio_extractor_2 import AudioExtractor
from transcriber_3 import Transcriber
from qa_generator_4 import QAGenerator

# Azure Blob Storage
from azure.storage.blob import BlobServiceClient


class CourseQAOrchestrator:
    def __init__(self, azure_connection_string: str, output_container: Optional[str] = None):
        self.downloader = AzureDownloader(azure_connection_string)
        self.extractor = AudioExtractor()
        self.transcriber = Transcriber("base")
        self.qa_generator = QAGenerator()
        
        # Initialize Azure Blob Service for output if container is provided
        self.output_container = output_container
        if output_container and azure_connection_string:
            try:
                self.blob_service_client = BlobServiceClient.from_connection_string(azure_connection_string)
                # Ensure container exists before using it
                self._ensure_container_exists(output_container)
                print(f" Output container '{output_container}' ready")
            except Exception as e:
                print(f"  Could not initialize Azure output storage: {e}")
                print("   Files will only be saved locally")
                self.blob_service_client = None
                self.output_container = None
        else:
            self.blob_service_client = None
    
    def _ensure_container_exists(self, container_name: str):
        """Create container if it doesn't exist, handle race conditions safely"""
        try:
            # Try to get container properties (this will fail if container doesn't exist)
            container_client = self.blob_service_client.get_container_client(container_name)
            container_client.get_container_properties()
            # Container exists, we're good to go
        except Exception as e:
            if "ContainerNotFound" in str(e) or "The specified container does not exist" in str(e):
                # Container doesn't exist, let's create it
                print(f" Creating output container '{container_name}'...")
                try:
                    self.blob_service_client.create_container(container_name)
                    print(f" Container '{container_name}' created successfully")
                except Exception as create_error:
                    # Handle race condition where container might have been created by another process
                    if "ContainerAlreadyExists" in str(create_error):
                        print(f"  Container '{container_name}' was created concurrently")
                    else:
                        # Re-raise other creation errors
                        raise create_error
            else:
                # Re-raise other errors (permission issues, network problems, etc.)
                raise e
    
    def process_course(self, container: str, filename: str, num_questions: int = 5, 
                      output_dir: str = "output", save_to_azure: bool = False) -> dict:
        """Run the complete pipeline with optional Azure storage"""
        
        print(f" Processing: {filename}")
        print(f"   Save to Azure: {save_to_azure}")
        
        # Step 1: Download
        print(" Downloading...")
        local_file = self.downloader.download_to_temp(container, filename)
        
        # Step 2: Extract audio
        print("🎵 Extracting audio...")
        audio_file = self.extractor.extract_audio(local_file)
        
        # Step 3: Transcribe
        print("🗣️  Transcribing...")
        transcript = self.transcriber.transcribe(audio_file)
        
        # Step 4: Generate Q&A
        print(" Generating Q&A...")
        qa_results = self.qa_generator.generate_qa(transcript, num_questions)
        
        # Step 5: Save results
        print("💾 Saving results...")
        output_files = self._save_results(filename, transcript, qa_results, output_dir, save_to_azure)
        
        # Step 6: Cleanup
        print("🧹 Cleaning up...")
        self._cleanup_files([local_file, audio_file])
        
        print(" Processing complete!")
        
        return {
            "filename": filename,
            "transcript_length": len(transcript),
            "questions_generated": len(qa_results.get("questions", [])),
            "output_files": output_files,
            "transcript_preview": transcript[:200] + "..." if len(transcript) > 200 else transcript,
            "saved_to_azure": save_to_azure
        }
    
    def _save_results(self, filename: str, transcript: str, qa: dict, 
                     output_dir: str, save_to_azure: bool = False) -> dict:
        """Save results locally and optionally to Azure"""
        
        # Create timestamp for unique filenames
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = Path(filename).stem
        file_prefix = f"{base_name}_{timestamp}"
        
        output_files = {}
        
        # 1. Always save locally
        Path(output_dir).mkdir(exist_ok=True)
        
        # Save transcript locally
        local_transcript_path = Path(output_dir) / f"{file_prefix}_transcript.txt"
        with open(local_transcript_path, "w", encoding="utf-8") as f:
            f.write(transcript)
        
        # Save Q&A locally
        local_qa_path = Path(output_dir) / f"{file_prefix}_qa.json"
        with open(local_qa_path, "w", encoding="utf-8") as f:
            json.dump(qa, f, indent=2, ensure_ascii=False)
        
        output_files["local"] = {
            "transcript": str(local_transcript_path),
            "qa": str(local_qa_path)
        }
        
        # 2. Save to Azure if requested and Azure storage is properly initialized
        azure_urls = {}
        if save_to_azure and self.blob_service_client and self.output_container:
            try:
                # Double-check container exists before uploading
                self._ensure_container_exists(self.output_container)
                
                # Upload transcript to Azure
                transcript_blob_name = f"transcripts/{file_prefix}_transcript.txt"
                transcript_url = self._upload_to_azure(
                    str(local_transcript_path), 
                    transcript_blob_name,
                    content_type="text/plain"
                )
                azure_urls["transcript"] = transcript_url
                
                # Upload Q&A to Azure
                qa_blob_name = f"qa/{file_prefix}_qa.json"
                qa_url = self._upload_to_azure(
                    str(local_qa_path),
                    qa_blob_name,
                    content_type="application/json"
                )
                azure_urls["qa"] = qa_url
                
                print(f"📤 Uploaded to Azure container: {self.output_container}")
                
            except Exception as e:
                print(f"  Azure upload failed: {e}")
                azure_urls["error"] = str(e)
                # Don't fail the entire process, just log the error
        
        if azure_urls:
            output_files["azure"] = azure_urls
        
        return output_files
    
    def _upload_to_azure(self, local_file_path: str, blob_name: str, content_type: str = None) -> str:
        """Upload a file to Azure Blob Storage"""
        blob_client = self.blob_service_client.get_blob_client(
            container=self.output_container,
            blob=blob_name
        )
        
        # Upload the file
        with open(local_file_path, "rb") as data:
            blob_client.upload_blob(data, overwrite=True, content_type=content_type)
        
        # Return the blob URL
        return blob_client.url
    
    def _cleanup_files(self, files: list):
        """Clean up temporary files"""
        import os
        for file in files:
            try:
                if os.path.exists(file):
                    os.remove(file)
            except:
                pass  # Ignore cleanup errors
    
    def process_from_blob_url(self, blob_url: str, num_questions: int = 5, 
                             output_dir: str = "output", save_to_azure: bool = False) -> dict:
        """
        Process course from full Azure Blob URL with optional Azure storage
        """
        from urllib.parse import urlparse, unquote
        
        # Parse the blob URL
        parsed = urlparse(blob_url)
        
        # Extract container and filename from path
        path = parsed.path.lstrip('/')
        parts = path.split('/')
        
        if len(parts) < 2:
            raise ValueError(f"Invalid blob URL format: {blob_url}")
        
        container = parts[0]
        filename = '/'.join(parts[1:])
        filename = unquote(filename)
        
        print(f" Processing from blob URL:")
        print(f"   • Container: {container}")
        print(f"   • Filename: {filename}")
        print(f"   • Save to Azure: {save_to_azure}")
        
        # Call the updated process_course method
        return self.process_course(container, filename, num_questions, output_dir, save_to_azure)