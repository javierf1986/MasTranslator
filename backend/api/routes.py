"""
API Routes for MasTranslator
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from typing import Optional
import os
import uuid
import shutil

from backend.services.translation_service import TranslationService
from backend.models.schemas import TranslationRequest, TranslationResponse, TranslationStatus
from backend.utils.logger import logger
from backend.utils.config import settings

router = APIRouter()

# Store active translations (in production, use Redis or database)
active_translations = {}


@router.post("/translate", response_model=TranslationResponse)
async def translate_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    source_lang: str = Form(...),
    target_lang: str = Form(...),
    preserve_formatting: bool = Form(True),
    enable_ocr: bool = Form(True)
):
    """
    Upload and translate a PDF document
    """
    # Validate file
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    
    # Check file size
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset
    
    if file_size > settings.max_file_size * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max size: {settings.max_file_size}MB"
        )
    
    # Generate job ID
    job_id = str(uuid.uuid4())
    
    # Save uploaded file
    upload_path = os.path.join(settings.upload_dir, f"{job_id}_{file.filename}")
    try:
        with open(upload_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        logger.error(f"Failed to save upload: {e}")
        raise HTTPException(status_code=500, detail="Failed to save file")
    
    logger.info(f"Job {job_id}: File uploaded - {file.filename}")
    
    # Initialize translation status
    active_translations[job_id] = {
        "status": "queued",
        "progress": 0,
        "message": "Translation queued",
        "filename": file.filename
    }
    
    # Start translation in background
    translation_service = TranslationService()
    background_tasks.add_task(
        translation_service.translate_document,
        job_id=job_id,
        input_path=upload_path,
        source_lang=source_lang,
        target_lang=target_lang,
        preserve_formatting=preserve_formatting,
        enable_ocr=enable_ocr,
        status_tracker=active_translations
    )
    
    return TranslationResponse(
        job_id=job_id,
        status="queued",
        message="Translation started"
    )


@router.get("/status/{job_id}", response_model=TranslationStatus)
async def get_translation_status(job_id: str):
    """
    Get translation job status
    """
    if job_id not in active_translations:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = active_translations[job_id]
    
    return TranslationStatus(
        job_id=job_id,
        status=job["status"],
        progress=job["progress"],
        message=job.get("message", ""),
        output_url=job.get("output_url"),
        error=job.get("error")
    )


@router.get("/download/{job_id}")
async def download_translated_document(job_id: str):
    """
    Download translated PDF
    """
    if job_id not in active_translations:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = active_translations[job_id]
    
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Translation not completed")
    
    output_path = job.get("output_path")
    if not output_path or not os.path.exists(output_path):
        raise HTTPException(status_code=404, detail="Output file not found")
    
    return FileResponse(
        output_path,
        media_type="application/pdf",
        filename=f"translated_{job['filename']}"
    )


@router.delete("/job/{job_id}")
async def cancel_translation(job_id: str):
    """
    Cancel a translation job
    """
    if job_id not in active_translations:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = active_translations[job_id]
    
    if job["status"] in ["queued", "processing"]:
        job["status"] = "cancelled"
        job["message"] = "Translation cancelled by user"
        return {"message": "Translation cancelled"}
    
    raise HTTPException(status_code=400, detail="Cannot cancel completed job")


@router.get("/languages")
async def get_supported_languages():
    """
    Get list of supported languages
    """
    return {
        "languages": settings.supported_languages
    }
