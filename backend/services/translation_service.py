"""
Main Translation Service
Orchestrates the entire translation workflow
"""
import os
from typing import Dict
import asyncio

from backend.services.pdf_processor import PDFProcessor
from backend.services.ocr_service import OCRService
from backend.services.llm_service import LLMService
from backend.models.schemas import TextBlock
from backend.utils.logger import logger
from backend.utils.config import settings


class TranslationService:
    """Main service orchestrating the translation workflow"""
    
    def __init__(self):
        self.pdf_processor = PDFProcessor()
        self.ocr_service = OCRService()
        self.llm_service = LLMService()
    
    async def translate_document(
        self,
        job_id: str,
        input_path: str,
        source_lang: str,
        target_lang: str,
        preserve_formatting: bool = True,
        enable_ocr: bool = True,
        status_tracker: Dict = None
    ):
        """
        Main translation workflow
        
        Args:
            job_id: Unique job identifier
            input_path: Path to input PDF
            source_lang: Source language code
            target_lang: Target language code
            preserve_formatting: Whether to preserve formatting
            enable_ocr: Whether to use OCR for image-based PDFs
            status_tracker: Dict to update job status
        """
        try:
            # Update status
            self._update_status(status_tracker, job_id, "processing", 0, "Starting translation...")
            
            # Step 1: Extract metadata
            logger.info(f"Job {job_id}: Extracting metadata")
            metadata = self.pdf_processor.extract_metadata(input_path)
            
            # Step 2: Extract text blocks
            logger.info(f"Job {job_id}: Extracting text")
            self._update_status(status_tracker, job_id, "processing", 10, "Extracting text...")
            
            if metadata.is_image_based and enable_ocr:
                logger.info(f"Job {job_id}: PDF is image-based, using OCR")
                text_blocks = await self._extract_with_ocr(input_path, metadata.num_pages)
            else:
                text_blocks = self.pdf_processor.extract_text_blocks(input_path)
            
            if not text_blocks:
                raise Exception("No text found in document")
            
            logger.info(f"Job {job_id}: Found {len(text_blocks)} text blocks")
            
            # Step 3: Translate text blocks
            logger.info(f"Job {job_id}: Translating text")
            self._update_status(status_tracker, job_id, "processing", 30, "Translating text...")
            
            translations = await self._translate_blocks(
                text_blocks,
                source_lang,
                target_lang,
                job_id,
                status_tracker
            )
            
            # Step 4: Create output PDF with overlays
            logger.info(f"Job {job_id}: Creating output PDF")
            self._update_status(status_tracker, job_id, "processing", 90, "Generating PDF...")
            
            output_filename = f"{job_id}_translated.pdf"
            output_path = os.path.join(settings.output_dir, output_filename)
            
            self.pdf_processor.create_overlay_pdf(
                input_path,
                output_path,
                translations
            )
            
            # Step 5: Complete
            output_url = f"/outputs/{output_filename}"
            self._update_status(
                status_tracker,
                job_id,
                "completed",
                100,
                "Translation completed successfully",
                output_url=output_url,
                output_path=output_path
            )
            
            logger.info(f"Job {job_id}: Translation completed - {output_path}")
            
        except Exception as e:
            logger.error(f"Job {job_id}: Translation failed - {e}")
            self._update_status(
                status_tracker,
                job_id,
                "failed",
                0,
                f"Translation failed: {str(e)}",
                error=str(e)
            )
    
    async def _extract_with_ocr(self, pdf_path: str, num_pages: int) -> list:
        """Extract text using OCR for all pages"""
        all_blocks = []
        
        for page_num in range(num_pages):
            logger.info(f"Running OCR on page {page_num + 1}/{num_pages}")
            blocks = self.ocr_service.extract_text_from_pdf_page(pdf_path, page_num)
            all_blocks.extend(blocks)
        
        return all_blocks
    
    async def _translate_blocks(
        self,
        text_blocks: list,
        source_lang: str,
        target_lang: str,
        job_id: str,
        status_tracker: Dict
    ) -> list:
        """Translate all text blocks"""
        translations = []
        total_blocks = len(text_blocks)
        batch_size = settings.translation_batch_size
        
        for i in range(0, total_blocks, batch_size):
            batch = text_blocks[i:i + batch_size]
            
            # Translate batch
            translated_texts = await self.llm_service.translate_batch(
                [block.text for block in batch],
                source_lang,
                target_lang
            )
            
            # Combine with original blocks
            for block, translated_text in zip(batch, translated_texts):
                translations.append({
                    "block": block,
                    "translated_text": translated_text
                })
            
            # Update progress
            progress = 30 + int((i / total_blocks) * 60)  # 30-90%
            self._update_status(
                status_tracker,
                job_id,
                "processing",
                progress,
                f"Translating... ({i + len(batch)}/{total_blocks} blocks)"
            )
        
        return translations
    
    def _update_status(
        self,
        tracker: Dict,
        job_id: str,
        status: str,
        progress: float,
        message: str,
        output_url: str = None,
        output_path: str = None,
        error: str = None
    ):
        """Update job status in tracker"""
        if tracker and job_id in tracker:
            tracker[job_id]["status"] = status
            tracker[job_id]["progress"] = progress
            tracker[job_id]["message"] = message
            
            if output_url:
                tracker[job_id]["output_url"] = output_url
            if output_path:
                tracker[job_id]["output_path"] = output_path
            if error:
                tracker[job_id]["error"] = error
