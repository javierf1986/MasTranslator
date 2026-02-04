"""
LangGraph Workflow Definition
Orchestrates the translation pipeline
"""
from typing import Dict, Any, TypedDict
from langgraph.graph import StateGraph, END
from backend.graph.nodes import (
    parse_document_node,
    extract_text_node,
    translate_node,
    render_pdf_node,
    quality_check_node
)
from backend.utils.logger import logger


class TranslationState(TypedDict):
    """State schema for translation workflow"""
    # Input
    job_id: str
    input_path: str
    source_lang: str
    target_lang: str
    enable_ocr: bool
    preserve_formatting: bool
    
    # Intermediate
    metadata: Any
    is_image_based: bool
    text_blocks: list
    translations: list
    quality_score: float
    quality_checks: dict
    
    # Output
    output_path: str
    final_output_path: str
    
    # Status
    status: str
    progress: float
    error: str


def should_use_ocr(state: TranslationState) -> str:
    """
    Conditional edge: Determine if OCR is needed
    """
    if state.get('is_image_based') and state.get('enable_ocr'):
        return "use_ocr"
    return "direct_extract"


def should_quality_check(state: TranslationState) -> str:
    """
    Conditional edge: Determine if quality check is needed
    """
    # For now, always skip quality check (can be enabled later)
    return "skip_quality"


def create_translation_workflow() -> StateGraph:
    """
    Create the LangGraph workflow for document translation
    
    Workflow:
    1. Parse document → Extract metadata
    2. Extract text → Use OCR if needed
    3. Translate → Process all text blocks
    4. Quality check → Validate translations (optional)
    5. Render PDF → Create output with overlays
    """
    
    # Create workflow graph
    workflow = StateGraph(TranslationState)
    
    # Add nodes
    workflow.add_node("parse_document", parse_document_node)
    workflow.add_node("extract_text", extract_text_node)
    workflow.add_node("translate", translate_node)
    workflow.add_node("quality_check", quality_check_node)
    workflow.add_node("render_pdf", render_pdf_node)
    
    # Define edges
    # Start → Parse Document
    workflow.set_entry_point("parse_document")
    
    # Parse Document → Extract Text
    workflow.add_edge("parse_document", "extract_text")
    
    # Extract Text → Translate
    workflow.add_edge("extract_text", "translate")
    
    # Translate → Quality Check (conditional)
    workflow.add_conditional_edges(
        "translate",
        should_quality_check,
        {
            "quality_check": "quality_check",
            "skip_quality": "render_pdf"
        }
    )
    
    # Quality Check → Render PDF
    workflow.add_edge("quality_check", "render_pdf")
    
    # Render PDF → END
    workflow.add_edge("render_pdf", END)
    
    logger.info("Translation workflow created")
    
    return workflow.compile()


# Create global workflow instance
translation_workflow = create_translation_workflow()
