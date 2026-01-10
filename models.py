# models.py
"""
Data models for the Course Q&A API
"""
from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any
from datetime import datetime
from urllib.parse import urlparse, unquote


class BlobInfo(BaseModel):
    """Parsed Azure Blob URL information"""
    account: str
    container: str
    filename: str
    full_url: str


class ProcessingRequest(BaseModel):
    """Request model for processing a course"""
    blob_url: str = Field(..., description="Full Azure Blob URL to the video/audio file")
    num_questions: Optional[int] = Field(
        default=5, 
        ge=1, 
        le=20, 
        description="Number of questions to generate (1-20, default: 5)"
    )
    save_to_azure: Optional[bool] = Field(
        default=False,
        description="Save output files to Azure Blob Storage (default: False)"
    )
    output_dir: Optional[str] = Field(
        default="output",
        description="Local directory to save output files (default: 'output')"
    )
    
    @validator('blob_url')
    def validate_blob_url(cls, v):
        """Validate that the URL is a proper Azure Blob URL"""
        if not v:
            raise ValueError("Blob URL cannot be empty")
        
        parsed = urlparse(v)
        if not parsed.scheme or not parsed.netloc:
            raise ValueError("Invalid URL format")
        
        return v
    
    @validator('output_dir')
    def validate_output_dir(cls, v):
        """Validate output directory name"""
        if not v or not v.strip():
            return "output"
        # Remove any path traversal attempts
        v = v.replace('..', '').replace('//', '/')
        return v.strip('/')


class ProcessingResponse(BaseModel):
    """Response model when starting a job"""
    job_id: str
    status: str
    message: str
    created_at: str
    blob_info: BlobInfo
    save_to_azure: bool = False


class JobStatusResponse(BaseModel):
    """Response model for job status"""
    job_id: str
    status: str
    created_at: str
    updated_at: str
    blob_url: str
    num_questions: int
    save_to_azure: bool
    error: Optional[str] = None


class ResultsResponse(BaseModel):
    """Response model for job results"""
    success: bool
    job_id: str
    status: str
    filename: str
    blob_url: str
    transcript_length: int
    questions_generated: int
    output_files: Dict[str, Any]
    transcript_preview: Optional[str] = None
    processing_time: Optional[float] = None
    saved_to_azure: Optional[bool] = False
    error: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    timestamp: str
    azure_configured: bool
    service: str = "Course Q&A Generator API"


# New models for file storage
class FileLocation(BaseModel):
    """Model for file location information"""
    local_path: Optional[str] = None
    azure_url: Optional[str] = None
    blob_container: Optional[str] = None
    blob_name: Optional[str] = None


class OutputFiles(BaseModel):
    """Model for output files information"""
    transcript: FileLocation
    qa: FileLocation
    metadata: Optional[Dict[str, Any]] = None


# Helper functions for blob URL parsing
def parse_blob_url(blob_url: str) -> BlobInfo:
    """Parse Azure Blob URL into components"""
    parsed = urlparse(blob_url)
    
    # Get path and remove query/fragment
    path = parsed.path.strip('/')
    if '?' in path:
        path = path.split('?')[0]
    
    parts = path.split('/')
    if len(parts) < 2:
        raise ValueError(f"Invalid blob URL format: {blob_url}")
    
    container = parts[0]
    filename = '/'.join(parts[1:])
    filename = unquote(filename)  # Decode URL encoding
    
    return BlobInfo(
        account=parsed.netloc.split('.')[0],
        container=container,
        filename=filename,
        full_url=blob_url
    )


def extract_filename(blob_url: str) -> str:
    """Extract just the filename from blob URL"""
    parsed = urlparse(blob_url)
    path = parsed.path
    
    if '?' in path:
        path = path.split('?')[0]
    
    filename = path.split('/')[-1]
    return unquote(filename) if filename else "unknown"


def create_output_structure(result: dict) -> Dict[str, Any]:
    """Convert orchestrator result to structured output format"""
    output_files = result.get("output_files", {})
    
    structured_output = {
        "local": {},
        "azure": {}
    }
    
    if "local" in output_files:
        structured_output["local"] = output_files["local"]
    
    if "azure" in output_files:
        structured_output["azure"] = output_files["azure"]
    
    return structured_output