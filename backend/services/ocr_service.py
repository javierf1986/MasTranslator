"""
OCR Service for extracting text from images and image-based PDFs
"""
from typing import List, Optional
import easyocr
import os

from backend.models.schemas import TextBlock
from backend.utils.logger import logger
from backend.utils.config import settings


class OCRService:
    """Service for OCR operations using EasyOCR"""
    
    def __init__(self):
        self.reader = None
        self.gpu = settings.ocr_gpu
        self.languages = settings.ocr_languages
        self.confidence_threshold = settings.ocr_confidence_threshold
    
    def _initialize_reader(self, languages: List[str]):
        """
        Lazy initialization of EasyOCR reader
        
        Args:
            languages: List of language codes to load
        """
        if self.reader is None:
            logger.info(f"Initializing EasyOCR with languages: {languages}")
            try:
                self.reader = easyocr.Reader(
                    languages,
                    gpu=self.gpu,
                    verbose=False
                )
                logger.info("EasyOCR initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize EasyOCR: {e}")
                raise
    
    def extract_text_from_image(
        self,
        image_path: str,
        languages: Optional[List[str]] = None,
        page_num: int = 0
    ) -> List[TextBlock]:
        """
        Extract text blocks from an image using OCR
        
        Args:
            image_path: Path to image file
            languages: Optional list of language codes (defaults to config)
            page_num: Page number for the text blocks
            
        Returns:
            List of TextBlock objects with OCR results
        """
        if languages is None:
            languages = self.languages
        
        # Initialize reader with required languages
        self._initialize_reader(languages)
        
        try:
            logger.info(f"Performing OCR on {image_path}")
            
            # Perform OCR
            # Returns list of (bbox, text, confidence)
            results = self.reader.readtext(image_path)
            
            text_blocks = []
            
            for bbox, text, confidence in results:
                # Filter by confidence
                if confidence < self.confidence_threshold:
                    continue
                
                # bbox is [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
                # Convert to simple rectangle
                x_coords = [point[0] for point in bbox]
                y_coords = [point[1] for point in bbox]
                
                x = min(x_coords)
                y = min(y_coords)
                width = max(x_coords) - x
                height = max(y_coords) - y
                
                text_blocks.append(TextBlock(
                    text=text,
                    x=x,
                    y=y,
                    width=width,
                    height=height,
                    page_num=page_num,
                    confidence=confidence
                ))
            
            logger.info(f"Extracted {len(text_blocks)} text blocks from image (OCR)")
            return text_blocks
            
        except Exception as e:
            logger.error(f"OCR failed: {e}")
            raise
    
    def extract_text_from_pdf_page(
        self,
        pdf_path: str,
        page_num: int,
        languages: Optional[List[str]] = None
    ) -> List[TextBlock]:
        """
        Extract text from a PDF page using OCR
        Renders page as image first, then performs OCR
        
        Args:
            pdf_path: Path to PDF file
            page_num: Page number (0-indexed)
            languages: Optional list of language codes
            
        Returns:
            List of TextBlock objects
        """
        from backend.services.pdf_processor import PDFProcessor
        
        # Render page as image
        temp_image_path = f"temp_page_{page_num}.png"
        
        try:
            pdf_processor = PDFProcessor()
            pdf_processor.render_page_as_image(pdf_path, page_num, temp_image_path)
            
            # Perform OCR on rendered image
            text_blocks = self.extract_text_from_image(
                temp_image_path,
                languages=languages,
                page_num=page_num
            )
            
            return text_blocks
            
        finally:
            # Clean up temp image
            if os.path.exists(temp_image_path):
                os.remove(temp_image_path)
    
    def detect_language(self, image_path: str) -> str:
        """
        Detect primary language in an image
        
        Args:
            image_path: Path to image file
            
        Returns:
            Detected language code
        """
        # Initialize with common languages for detection
        detection_langs = ['en', 'es', 'fr', 'de', 'zh_sim', 'ja', 'ko']
        self._initialize_reader(detection_langs)
        
        try:
            results = self.reader.readtext(image_path, detail=1)
            
            # For now, return 'en' as default
            # More sophisticated detection could analyze the characters
            return 'en'
            
        except Exception as e:
            logger.error(f"Language detection failed: {e}")
            return 'en'  # Default fallback
