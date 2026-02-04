"""
LangGraph Workflow Nodes
Individual processing steps in the translation pipeline
"""
from typing import Dict, Any, List
from backend.services.pdf_processor import PDFProcessor
from backend.services.ocr_service import OCRService
from backend.services.llm_service import LLMService
from backend.models.schemas import TextBlock
from backend.utils.logger import logger


async def parse_document_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Node: Parse PDF and extract metadata
    """
    logger.info(f"[Node] Parsing document: {state['input_path']}")
    
    pdf_processor = PDFProcessor()
    metadata = pdf_processor.extract_metadata(state['input_path'])
    
    state['metadata'] = metadata
    state['is_image_based'] = metadata.is_image_based
    
    logger.info(f"[Node] Document parsed - {metadata.num_pages} pages, image-based: {metadata.is_image_based}")
    
    return state


async def extract_text_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Node: Extract text blocks from PDF
    Uses OCR if document is image-based
    """
    logger.info("[Node] Extracting text blocks")
    
    if state.get('is_image_based') and state.get('enable_ocr'):
        # Use OCR
        logger.info("[Node] Using OCR for image-based PDF")
        ocr_service = OCRService()
        text_blocks = []
        
        for page_num in range(state['metadata'].num_pages):
            blocks = ocr_service.extract_text_from_pdf_page(
                state['input_path'],
                page_num
            )
            text_blocks.extend(blocks)
    else:
        # Extract text directly
        pdf_processor = PDFProcessor()
        text_blocks = pdf_processor.extract_text_blocks(state['input_path'])
    
    state['text_blocks'] = text_blocks
    logger.info(f"[Node] Extracted {len(text_blocks)} text blocks")
    
    return state


async def translate_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Node: Translate extracted text blocks
    """
    logger.info("[Node] Translating text blocks")
    
    llm_service = LLMService()
    text_blocks: List[TextBlock] = state['text_blocks']
    
    translations = []
    for i, block in enumerate(text_blocks):
        logger.info(f"[Node] Translating block {i+1}/{len(text_blocks)}")
        
        translated_text = await llm_service.translate_text(
            block.text,
            state['source_lang'],
            state['target_lang']
        )
        
        translations.append({
            'block': block,
            'translated_text': translated_text
        })
    
    state['translations'] = translations
    logger.info(f"[Node] Translated {len(translations)} blocks")
    
    return state


async def render_pdf_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Node: Render final PDF with translations overlaid
    """
    logger.info("[Node] Rendering output PDF")
    
    pdf_processor = PDFProcessor()
    output_path = pdf_processor.create_overlay_pdf(
        state['input_path'],
        state['output_path'],
        state['translations']
    )
    
    state['final_output_path'] = output_path
    logger.info(f"[Node] PDF rendered: {output_path}")
    
    return state


async def quality_check_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Node: Optional quality check on translations
    """
    logger.info("[Node] Running quality checks")
    
    # Placeholder for quality metrics
    state['quality_score'] = 0.95
    state['quality_checks'] = {
        'all_blocks_translated': len(state['translations']) == len(state['text_blocks']),
        'no_empty_translations': all(t['translated_text'] for t in state['translations'])
    }
    
    logger.info(f"[Node] Quality score: {state['quality_score']}")
    
    return state
