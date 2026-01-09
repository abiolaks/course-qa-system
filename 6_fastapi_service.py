# 6_fastapi_service.py
"""
FastAPI service to expose the pipeline
"""
from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel
from typing import Optional
import uuid
import asyncio
from pathlib import Path

app = FastAPI(title="Course Q&A Generator", version="1.0")

# In-memory storage for jobs (for simplicity)
jobs = {}

class ProcessingRequest(BaseModel):
    container: str
    filename: str
    num_questions: Optional[int] = 5
    model_size: Optional[str] = "base"

class ProcessingResponse(BaseModel):
    job_id: str
    status: str
    message: str

@app.get("/")
async def root():
    return {
        "service": "Course Q&A Generator",
        "endpoints": {
            "process": "POST /process - Start processing a course",
            "status": "GET /status/{job_id} - Check job status",
            "results": "GET /results/{job_id} - Get results"
        }
    }

@app.post("/process", response_model=ProcessingResponse)
async def process_course(request: ProcessingRequest, background_tasks: BackgroundTasks):
    """Start processing a course"""
    
    # Generate job ID
    job_id = str(uuid.uuid4())
    
    # Store initial job info
    jobs[job_id] = {
        "status": "pending",
        "request": request.dict(),
        "results": None,
        "error": None
    }
    
    # Start processing in background
    background_tasks.add_task(
        run_processing_pipeline,
        job_id,
        request
    )
    
    return ProcessingResponse(
        job_id=job_id,
        status="started",
        message=f"Processing {request.filename}"
    )

@app.get("/status/{job_id}")
async def get_status(job_id: str):
    """Check processing status"""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return jobs[job_id]

@app.get("/results/{job_id}")
async def get_results(job_id: str):
    """Get processing results"""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = jobs[job_id]
    
    if job["status"] == "completed":
        return job["results"]
    elif job["status"] == "failed":
        raise HTTPException(status_code=500, detail=job.get("error", "Unknown error"))
    else:
        return {"status": job["status"], "message": "Still processing..."}

async def run_processing_pipeline(job_id: str, request: ProcessingRequest):
    """Background task to run the pipeline"""
    try:
        # Update status
        jobs[job_id]["status"] = "processing"
        
        # Import here to avoid circular imports
        from 5_orchestrator import CourseQAOrchestrator
        
        # Initialize orchestrator (in real app, load from config)
        orchestrator = CourseQAOrchestrator(
            azure_connection_string="YourAzureConnectionString"
        )
        
        # Run pipeline
        results = orchestrator.process_course(
            container=request.container,
            filename=request.filename,
            output_dir=f"output/{job_id}"
        )
        
        # Store results
        jobs[job_id]["status"] = "completed"
        jobs[job_id]["results"] = results
        
    except Exception as e:
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = str(e)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "Course Q&A Generator"}

# Run with: uvicorn 6_fastapi_service:app --reload