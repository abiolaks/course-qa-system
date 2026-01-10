# job_store.py
"""
Simple in-memory job store
"""
import uuid
from datetime import datetime
from typing import Dict, Optional
from models import BlobInfo, ProcessingRequest


class Job:
    """Job data class"""
    def __init__(self, job_id: str, request: ProcessingRequest, blob_info: BlobInfo):
        self.job_id = job_id
        self.request = request
        self.blob_info = blob_info
        self.status = "pending"
        self.results = None
        self.error = None
        self.created_at = datetime.now()
        self.updated_at = datetime.now()
    
    def to_dict(self):
        """Convert job to dictionary"""
        return {
            "job_id": self.job_id,
            "status": self.status,
            "request": self.request.dict(),
            "blob_info": self.blob_info.dict(),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "error": self.error,
            "results": self.results
        }


class JobStore:
    """Simple job store (in production, use Redis or database)"""
    
    def __init__(self):
        self.jobs: Dict[str, Job] = {}
    
    def create_job(self, request: ProcessingRequest, blob_info: BlobInfo) -> Job:
        """Create a new job"""
        job_id = str(uuid.uuid4())
        job = Job(job_id, request, blob_info)
        self.jobs[job_id] = job
        return job
    
    def get_job(self, job_id: str) -> Optional[Job]:
        """Get job by ID"""
        return self.jobs.get(job_id)
    
    def update_job_status(self, job_id: str, status: str, results=None, error=None):
        """Update job status"""
        job = self.jobs.get(job_id)
        if job:
            job.status = status
            job.updated_at = datetime.now()
            if results:
                job.results = results
            if error:
                job.error = error
    
    def list_jobs(self, limit: int = 20, offset: int = 0) -> list:
        """List all jobs with pagination"""
        job_list = list(self.jobs.values())
        job_list.sort(key=lambda x: x.created_at, reverse=True)
        return job_list[offset:offset + limit]


# Global job store instance
job_store = JobStore()