# main.py
from fastapi import FastAPI, HTTPException, BackgroundTasks
import os
import logging
from datetime import datetime
from uuid import uuid4
import pickle
import atexit

# Import your models
from models import (
    ProcessingRequest, ProcessingResponse, JobStatusResponse, 
    ResultsResponse, HealthResponse, parse_blob_url
)

# Import your orchestrator
from orchestrator import CourseQAOrchestrator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Course QA Generator API",
    description="API for processing course videos and generating Q&A with Azure storage",
    version="2.0.0"
)

# Load configuration
AZURE_CONNECTION_STRING = os.getenv("AZURE_CONNECTION_STRING","DefaultEndpointsProtocol=https;AccountName=coursevideostore;AccountKey=LoF6G2SM/K9lR3s0zt4+C8UYQgDOm+bjY7MG4/2bxOgEb4HCnpa2RbVHawgnPRWT2JMD3H1450Cs+AStfmpCDQ==;EndpointSuffix=core.windows.net")
AZURE_OUTPUT_CONTAINER = os.getenv("AZURE_OUTPUT_CONTAINER", "course-output")

# Store processing jobs (in production, use a database)


# Change this line:
# processing_jobs = {}

# To use file persistence:
JOBS_FILE = "processing_jobs.pkl"

def load_jobs():
    """Load jobs from file"""
    try:
        with open(JOBS_FILE, "rb") as f:
            return pickle.load(f)
    except FileNotFoundError:
        return {}

def save_jobs():
    """Save jobs to file"""
    with open(JOBS_FILE, "wb") as f:
        pickle.dump(processing_jobs, f)

# Load existing jobs
processing_jobs = load_jobs()

# Save jobs on exit
atexit.register(save_jobs)

# Also save after each job update in your background task:
async def process_video_task(job_id: str, blob_url: str, num_questions: int, 
                           output_dir: str, save_to_azure: bool):
    try:
        # ... your existing code ...
        
        # After updating job status, save to file
        save_jobs()
        
    except Exception as e:
        # Update job with error and save
        processing_jobs[job_id]["status"] = "failed"
        processing_jobs[job_id]["updated_at"] = datetime.now().isoformat()
        processing_jobs[job_id]["error"] = str(e)
        save_jobs()


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Course QA Generator API v2",
        "endpoints": {
            "process": "/process (POST)",
            "jobs": "/jobs/{job_id} (GET)",
            "health": "/health (GET)",
            "docs": "/docs"
        }
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        azure_configured=bool(AZURE_CONNECTION_STRING)
    )


@app.post("/process", response_model=ProcessingResponse, tags=["Processing"])
async def process_video(request: ProcessingRequest, background_tasks: BackgroundTasks):
    """
    Process a video from Azure Blob Storage
    
    - **blob_url**: Full Azure Blob URL
    - **num_questions**: Number of questions to generate (1-20, default: 5)
    - **save_to_azure**: Save output to Azure Blob Storage (default: False)
    - **output_dir**: Local output directory (default: "output")
    """
    try:
        if not AZURE_CONNECTION_STRING:
            raise HTTPException(
                status_code=500,
                detail="Azure connection string not configured. Set AZURE_CONNECTION_STRING environment variable."
            )
        
        # Parse blob URL
        blob_info = parse_blob_url(request.blob_url)
        
        # Generate job ID
        job_id = str(uuid4())
        
        # Store job information
        processing_jobs[job_id] = {
            "job_id": job_id,
            "status": "processing",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "blob_url": request.blob_url,
            "num_questions": request.num_questions,
            "save_to_azure": request.save_to_azure,
            "output_dir": request.output_dir,
            "blob_info": blob_info.dict(),
            "result": None,
            "error": None
        }
        
        # Start background processing
        background_tasks.add_task(
            process_video_task,
            job_id,
            request.blob_url,
            request.num_questions,
            request.output_dir,
            request.save_to_azure
        )
        
        return ProcessingResponse(
            job_id=job_id,
            status="processing",
            message="Job started successfully",
            created_at=processing_jobs[job_id]["created_at"],
            blob_info=blob_info,
            save_to_azure=request.save_to_azure
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to start processing: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/jobs/{job_id}", response_model=JobStatusResponse, tags=["Jobs"])
async def get_job_status(job_id: str):
    """Get status of a processing job"""
    if job_id not in processing_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = processing_jobs[job_id]
    
    return JobStatusResponse(
        job_id=job_id,
        status=job["status"],
        created_at=job["created_at"],
        updated_at=job["updated_at"],
        blob_url=job["blob_url"],
        num_questions=job["num_questions"],
        save_to_azure=job["save_to_azure"],
        error=job.get("error")
    )


@app.get("/jobs/{job_id}/results", response_model=ResultsResponse, tags=["Jobs"])
async def get_job_results(job_id: str):
    """Get results of a completed processing job"""
    if job_id not in processing_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = processing_jobs[job_id]
    
    if job["status"] == "processing":
        raise HTTPException(status_code=202, detail="Job still processing")
    
    if job["status"] == "failed":
        raise HTTPException(
            status_code=500,
            detail=f"Job failed: {job.get('error', 'Unknown error')}"
        )
    
    if not job.get("result"):
        raise HTTPException(status_code=404, detail="Results not available")
    
    result = job["result"]
    
    return ResultsResponse(
        success=True,
        job_id=job_id,
        status=job["status"],
        filename=result.get("filename", ""),
        blob_url=job["blob_url"],
        transcript_length=result.get("transcript_length", 0),
        questions_generated=result.get("questions_generated", 0),
        output_files=result.get("output_files", {}),
        transcript_preview=result.get("transcript_preview"),
        processing_time=result.get("processing_time"),
        saved_to_azure=result.get("saved_to_azure", False),
        error=result.get("error")
    )


# Background task function
async def process_video_task(job_id: str, blob_url: str, num_questions: int, 
                           output_dir: str, save_to_azure: bool):
    """Background task to process video"""
    try:
        # Initialize orchestrator
        orchestrator = CourseQAOrchestrator(
            azure_connection_string=AZURE_CONNECTION_STRING,
            output_container=AZURE_OUTPUT_CONTAINER if save_to_azure else None
        )
        
        # Update job status
        processing_jobs[job_id]["updated_at"] = datetime.now().isoformat()
        
        logger.info(f"Starting processing for job {job_id}: {blob_url}")
        
        # Process the video
        result = orchestrator.process_from_blob_url(
            blob_url=blob_url,
            num_questions=num_questions,
            output_dir=output_dir,
            save_to_azure=save_to_azure
        )
        
        # Store result
        processing_jobs[job_id]["status"] = "completed"
        processing_jobs[job_id]["updated_at"] = datetime.now().isoformat()
        processing_jobs[job_id]["result"] = result
        
        logger.info(f"Job {job_id} completed successfully")
        
    except Exception as e:
        # Update job with error
        processing_jobs[job_id]["status"] = "failed"
        processing_jobs[job_id]["updated_at"] = datetime.now().isoformat()
        processing_jobs[job_id]["error"] = str(e)
        
        logger.error(f"Job {job_id} failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    
    # Run the app
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )