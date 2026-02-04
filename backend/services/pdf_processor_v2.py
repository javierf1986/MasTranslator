"""
PDF Processing Service V2 - Box-Aware Architecture
Uses container-based text extraction respecting document structure
"""
import fitz  # PyMuPDF
from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass
import json

from backend.models.schemas import TextBlock, DocumentMetadata
from backend.utils.logger import logger
from backend.services.style_handler import (
    extract_styled_segments, 
    apply_rich_text, 
    StyledSegment
)
from backend.services.segment_translator import SegmentTranslator


@dataclass
class TextBox:
    """Represents a container/box in the PDF with its constraints"""
    box_id: str
    page_num: int
    x: float
    y: float
    width: float
    height: float
    original_text: str
    font_size: float
    font_name: str
    is_bold: bool
    is_italic: bool
    text_color: Tuple[float, float, float]
    background_color: Tuple[float, float, float]
    max_chars_per_line: int
    max_lines: int
    max_font_size: float
    min_font_size: float
    styled_segments: Optional[List[StyledSegment]] = None  # Store styled segments
    
    # Hierarchy support (Part 3)
    parent: Optional['TextBox'] = None
    children: List['TextBox'] = None
    depth: int = 0  # 0 = root, 1 = first level child, etc.
    
    def __post_init__(self):
        """Initialize mutable default values"""
        if self.children is None:
            self.children = []
    
    @property
    def rect(self) -> fitz.Rect:
        """Get bounding rectangle"""
        return fitz.Rect(self.x, self.y, self.x + self.width, self.y + self.height)
    
    @property
    def area(self) -> float:
        """Get container area"""
        return self.width * self.height


def _is_contained(child_rect: fitz.Rect, parent_rect: fitz.Rect, threshold: float = 0.85) -> bool:
    """Check if child rectangle is contained within parent rectangle
    
    Args:
        child_rect: Child bounding box
        parent_rect: Parent bounding box
        threshold: Minimum overlap ratio (default 0.85 = 85%)
        
    Returns:
        True if child is contained within parent
    """
    if not parent_rect.intersects(child_rect):
        return False
    
    intersection = parent_rect & child_rect
    child_area = child_rect.width * child_rect.height
    
    if child_area == 0:
        return False
    
    overlap_area = intersection.width * intersection.height
    overlap_ratio = overlap_area / child_area
    
    return overlap_ratio > threshold


def build_container_hierarchy(containers: List[TextBox], max_depth: int = 3) -> List[TextBox]:
    """Build hierarchical structure from flat list of containers
    
    Args:
        containers: Flat list of TextBox containers
        max_depth: Maximum hierarchy depth (default 3)
        
    Returns:
        List of root containers (with children populated)
    """
    if not containers:
        return []
    
    # Sort by area (largest first) to process parents before children
    sorted_containers = sorted(containers, key=lambda c: c.area, reverse=True)
    
    # Reset hierarchy fields
    for container in sorted_containers:
        container.parent = None
        container.children = []
        container.depth = 0
    
    # Detect containment relationships
    for i, parent in enumerate(sorted_containers):
        for child in sorted_containers[i+1:]:  # Only check smaller containers
            # Skip if child already has a parent
            if child.parent is not None:
                continue
            
            # Check if child is contained in parent
            if _is_contained(child.rect, parent.rect):
                # Check depth limit
                if parent.depth < max_depth:
                    parent.children.append(child)
                    child.parent = parent
                    child.depth = parent.depth + 1
                    
                    logger.debug(f"Container {child.box_id} is child of {parent.box_id} (depth {child.depth})")
    
    # Return only root containers (no parent)
    roots = [c for c in sorted_containers if c.parent is None]
    
    # Log hierarchy stats
    total_children = sum(len(c.children) for c in sorted_containers)
    logger.info(f"Built hierarchy: {len(roots)} roots, {total_children} parent-child relationships")
    
    return roots


def extract_text_excluding_children(
    container: TextBox,
    page: fitz.Page,
    all_blocks: List[Dict]
) -> Tuple[str, List[Dict]]:
    """Extract text and spans for a container, excluding children's areas
    
    Args:
        container: Container to extract text from
        page: PDF page
        all_blocks: All text blocks from page.get_text("dict")
        
    Returns:
        Tuple of (text_string, spans_list) excluding child areas
    """
    box_rect = container.rect
    spans_in_container = []
    
    for block in all_blocks:
        if block.get("type") == 0:  # Text block
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    span_rect = fitz.Rect(span["bbox"])
                    
                    # Check if span is in this container
                    if box_rect.contains(span_rect) or box_rect.intersects(span_rect):
                        overlap = box_rect & span_rect
                        span_area = span_rect.width * span_rect.height
                        if span_area == 0:
                            continue
                        overlap_area = overlap.width * overlap.height
                        
                        # Only include if >30% overlap
                        if overlap_area / span_area > 0.3:
                            # Check if this span falls in any child container
                            is_in_child = False
                            for child in container.children:
                                child_rect = child.rect
                                if child_rect.contains(span_rect):
                                    is_in_child = True
                                    break
                            
                            # Only add if NOT in a child
                            if not is_in_child:
                                spans_in_container.append({
                                    "text": span.get("text", ""),
                                    "y": span_rect.y0,
                                    "x": span_rect.x0,
                                    "font_size": span.get("size", 8.0),
                                    "font_name": span.get("font", ""),
                                    "color": span.get("color", 0),
                                    "bbox": span["bbox"]
                                })
    
    # Sort spans by position
    spans_in_container.sort(key=lambda s: (s["y"], s["x"]))
    
    # Build text from spans
    if not spans_in_container:
        return "", []
    
    box_text = []
    current_y = spans_in_container[0]["y"]
    y_threshold = 3
    prev_text = ""
    
    for span in spans_in_container:
        current_text = span["text"]
        
        # Skip duplicates
        if current_text == prev_text:
            continue
        
        # New line detection
        if abs(span["y"] - current_y) > y_threshold:
            box_text.append("\n")
            current_y = span["y"]
        else:
            if box_text and box_text[-1] != "\n":
                box_text.append(" ")
        
        box_text.append(current_text)
        prev_text = current_text
    
    combined_text = "".join(box_text).strip()
    return combined_text, spans_in_container


def refine_container_text_hierarchy(
    containers: List[TextBox],
    page: fitz.Page,
    all_blocks: List[Dict]
) -> None:
    """Refine text extraction for containers with children
    
    Updates original_text and styled_segments for parent containers
    to exclude child content.
    
    Args:
        containers: List of all containers
        page: PDF page
        all_blocks: All text blocks from page
    """
    # Find containers with children
    parents = [c for c in containers if c.children]
    
    if not parents:
        return
    
    logger.info(f"Refining text for {len(parents)} parent containers...")
    
    for parent in parents:
        # Re-extract text excluding children
        refined_text, refined_spans = extract_text_excluding_children(
            parent, page, all_blocks
        )
        
        if refined_text != parent.original_text:
            logger.debug(f"Container {parent.box_id}: Refined text from "
                        f"{len(parent.original_text)} to {len(refined_text)} chars")
            parent.original_text = refined_text
            
            # Re-extract styled segments if needed
            if refined_spans:
                from backend.services.style_handler import extract_styled_segments
                parent.styled_segments = extract_styled_segments(refined_spans)


class PDFProcessorV2:
    """Box-aware PDF processor that respects document structure"""
    
    def __init__(self):
        self.dpi = 300
    
    def find_text_containers(self, pdf_path: str, page_num: int = 0) -> List[TextBox]:
        """
        Find actual drawn boxes/containers in the PDF and map text to them.
        This respects the document's structure rather than arbitrary line extraction.
        
        Args:
            pdf_path: Path to PDF file
            page_num: Page number to analyze
            
        Returns:
            List of TextBox objects with calculated constraints
        """
        try:
            doc = fitz.open(pdf_path)
            page = doc[page_num]
            
            # Get page dimensions
            page_rect = page.rect
            page_width = page_rect.width
            page_height = page_rect.height
            
            # Find drawn rectangles (actual boxes in the document)
            drawings = page.get_drawings()
            
            # Filter for actual text containers (not decorations or borders)
            containers = []
            for i, drawing in enumerate(drawings):
                if drawing.get("type") == "f" or drawing.get("type") == "s":  # fill or stroke
                    rect = drawing.get("rect")
                    if not rect:
                        continue
                    
                    x, y, x1, y1 = rect
                    width = x1 - x
                    height = y1 - y
                    
                    # Filter out:
                    # - Full-page borders (>90% of page size)
                    # - Tiny decorations (<15px wide or <8px tall)
                    # - Very thin lines (<3px in any dimension)
                    if width > page_width * 0.9 or height > page_height * 0.9:
                        continue
                    if width < 15 or height < 8:
                        continue
                    if width < 3 or height < 3:
                        continue
                    
                    # Get background color
                    bg_color = drawing.get("fill", (1.0, 1.0, 1.0))
                    if isinstance(bg_color, (list, tuple)) and len(bg_color) >= 3:
                        bg_color = tuple(bg_color[:3])
                    else:
                        bg_color = (1.0, 1.0, 1.0)
                    
                    containers.append({
                        "box_id": f"p{page_num}_b{i}",
                        "rect": fitz.Rect(x, y, x1, y1),
                        "background_color": bg_color
                    })
            
            logger.info(f"Found {len(containers)} potential text containers on page {page_num}")
            
            # Now map text to these containers
            text_boxes = []
            blocks = page.get_text("dict")["blocks"]
            
            for container in containers:
                box_rect = container["rect"]
                box_text = []
                font_sizes = []
                font_names = []
                text_colors = []
                bold_count = 0
                italic_count = 0
                total_chars = 0
                
                # Find all text that falls within this container
                # Store spans with their positions to preserve layout
                spans_in_container = []
                
                for block in blocks:
                    if block.get("type") == 0:  # Text block
                        for line in block.get("lines", []):
                            for span in line.get("spans", []):
                                span_rect = fitz.Rect(span["bbox"])
                                
                                # Check if span is inside or significantly overlaps container
                                if box_rect.contains(span_rect) or box_rect.intersects(span_rect):
                                    overlap = box_rect & span_rect
                                    span_area = span_rect.width * span_rect.height
                                    overlap_area = overlap.width * overlap.height
                                    
                                    # Only include if >30% overlap
                                    if overlap_area / span_area > 0.3:
                                        text = span.get("text", "")
                                        font_size = span.get("size", 8.0)
                                        font_name = span.get("font", "")
                                        color = span.get("color", 0)
                                        
                                        # Store span with position for sorting
                                        spans_in_container.append({
                                            "text": text,
                                            "y": span_rect.y0,
                                            "x": span_rect.x0,
                                            "font_size": font_size,
                                            "font_name": font_name,
                                            "color": color
                                        })
                                        
                                        total_chars += len(text)
                                        font_sizes.append(font_size)
                                        font_names.append(font_name)
                                        text_colors.append(color)
                                        
                                        font = font_name.lower()
                                        if "bold" in font:
                                            bold_count += 1
                                        if "italic" in font or "oblique" in font:
                                            italic_count += 1
                
                # Sort spans by position (top to bottom, left to right) to preserve layout
                spans_in_container.sort(key=lambda s: (s["y"], s["x"]))
                
                # Reconstruct text preserving line breaks
                if spans_in_container:
                    current_y = spans_in_container[0]["y"]
                    y_threshold = 3  # Reduced threshold for line detection
                    prev_text = ""
                    
                    for span in spans_in_container:
                        current_text = span["text"]
                        
                        # Skip duplicate consecutive text
                        if current_text == prev_text:
                            continue
                        
                        # If Y position changed significantly (new line), add line break
                        if abs(span["y"] - current_y) > y_threshold:
                            box_text.append("\n")
                            current_y = span["y"]
                        else:
                            # Same line, add space if not first item and previous wasn't newline
                            if box_text and box_text[-1] != "\n":
                                box_text.append(" ")
                        
                        box_text.append(current_text)
                        prev_text = current_text
                
                # Skip empty containers
                if not box_text:
                    continue
                
                # Aggregate text and style info
                combined_text = "".join(box_text).strip()
                
                # Filter out logo/watermark containers
                # Characteristics: very small text in large container (low density)
                # BUT: Don't skip important UI labels like SIZE, SPEED, ARMOR CLASS
                text_density = total_chars / (box_rect.width * box_rect.height) if (box_rect.width * box_rect.height) > 0 else 0
                
                # Check if this looks like an important label (despite low density)
                important_keywords = ['SIZE', 'SPEED', 'ARMOR', 'CLASS', 'HIT', 'POINTS', 'INITIATIVE', 'PROFICIENCY']
                is_important = any(keyword in combined_text.upper() for keyword in important_keywords)
                
                if text_density < 0.01 and total_chars < 30 and not is_important:
                    logger.info(f"Skipping low-density container (likely logo/watermark): {combined_text[:30]}...")
                    continue
                avg_font_size = sum(font_sizes) / len(font_sizes) if font_sizes else 8.0
                max_font_size = max(font_sizes) if font_sizes else 8.0
                min_font_size = min(font_sizes) if font_sizes else 5.0
                primary_font = max(set(font_names), key=font_names.count) if font_names else ""
                
                # Determine primary color
                if text_colors:
                    primary_color_int = max(set(text_colors), key=text_colors.count)
                    r = (primary_color_int >> 16) & 0xFF
                    g = (primary_color_int >> 8) & 0xFF
                    b = primary_color_int & 0xFF
                    text_color = (r / 255.0, g / 255.0, b / 255.0)
                else:
                    text_color = (0.0, 0.0, 0.0)
                
                is_bold = bold_count > len(font_names) / 2 if font_names else False
                is_italic = italic_count > len(font_names) / 2 if font_names else False
                
                # Calculate constraints for this box
                # Average character width is approximately 0.53 * font_size
                avg_char_width = avg_font_size * 0.53
                max_chars_per_line = int(box_rect.width / avg_char_width) if avg_char_width > 0 else 10
                
                # Line height is approximately 1.2 * font_size
                line_height = avg_font_size * 1.2
                max_lines = int(box_rect.height / line_height) if line_height > 0 else 1
                
                # Extract styled segments for this container
                styled_segs = extract_styled_segments(spans_in_container)
                
                text_box = TextBox(
                    box_id=container["box_id"],
                    page_num=page_num,
                    x=box_rect.x0,
                    y=box_rect.y0,
                    width=box_rect.width,
                    height=box_rect.height,
                    original_text=combined_text,
                    font_size=avg_font_size,
                    font_name=primary_font,
                    is_bold=is_bold,
                    is_italic=is_italic,
                    text_color=text_color,
                    background_color=container["background_color"],
                    max_chars_per_line=max_chars_per_line,
                    max_lines=max_lines,
                    max_font_size=max_font_size,
                    min_font_size=min_font_size,
                    styled_segments=styled_segs  # Store styled segments
                )
                
                text_boxes.append(text_box)
            
            # Build hierarchical structure
            logger.info("Building container hierarchy...")
            root_containers = build_container_hierarchy(text_boxes)
            
            # Refine text extraction for parents (exclude children's text)
            refine_container_text_hierarchy(text_boxes, page, blocks)
            
            doc.close()
            logger.info(f"Mapped {len(text_boxes)} text boxes on page {page_num}")
            
            # Log hierarchy info
            depth_counts = {}
            for box in text_boxes:
                depth_counts[box.depth] = depth_counts.get(box.depth, 0) + 1
            
            logger.info(f"Hierarchy: {depth_counts.get(0, 0)} roots, "
                       f"{depth_counts.get(1, 0)} level-1 children, "
                       f"{depth_counts.get(2, 0)} level-2 children")
            
            return text_boxes
            
        except Exception as e:
            logger.error(f"Failed to find text containers: {e}")
            raise
    
    def extract_text_blocks_container_aware(
        self,
        pdf_path: str,
        page_num: Optional[int] = None
    ) -> List[TextBlock]:
        """
        Extract text blocks using container-aware approach.
        Respects document structure by identifying actual boxes first.
        
        Args:
            pdf_path: Path to PDF file
            page_num: Optional specific page number (0-indexed)
            
        Returns:
            List of TextBlock objects with proper constraints
        """
        try:
            doc = fitz.open(pdf_path)
            text_blocks = []
            
            pages = [page_num] if page_num is not None else range(len(doc))
            
            for page_idx in pages:
                logger.info(f"Extracting text containers from page {page_idx}")
                
                # Find actual containers
                text_boxes = self.find_text_containers(pdf_path, page_idx)
                
                # Convert TextBox to TextBlock
                for box in text_boxes:
                    # Skip if text is too short or likely junk
                    if len(box.original_text.strip()) < 2:
                        continue
                    
                    # Filter junk text
                    if self._is_junk_text(box.original_text):
                        continue
                    
                    text_block = TextBlock(
                        page_num=box.page_num,
                        x=box.x,
                        y=box.y,
                        width=box.width,
                        height=box.height,
                        text=box.original_text,
                        font_name=box.font_name,
                        font_size=box.font_size,
                        text_color=box.text_color,
                        is_bold=box.is_bold,
                        is_italic=box.is_italic,
                        alignment="left",  # Could be detected from text position
                        background_color=box.background_color
                    )
                    
                    text_blocks.append(text_block)
                
                logger.info(f"Extracted {len([b for b in text_blocks if b.page_num == page_idx])} valid text blocks from page {page_idx}")
            
            doc.close()
            return text_blocks
            
        except Exception as e:
            logger.error(f"Failed to extract text blocks: {e}")
            raise
    
    def _is_junk_text(self, text: str) -> bool:
        """Filter out junk text patterns"""
        text = text.strip().lower()
        
        # Empty or very short
        if len(text) < 2:
            return True
        
        # Page numbers alone
        if text.isdigit():
            return True
        
        # Single characters
        if len(text) == 1 and text not in ["i", "a"]:
            return True
        
        # Watermarks
        junk_patterns = ["draft", "confidential", "watermark", "copy"]
        if any(pattern in text for pattern in junk_patterns):
            return True
        
        return False
    
    def extract_metadata(self, pdf_path: str) -> DocumentMetadata:
        """Extract PDF metadata"""
        try:
            doc = fitz.open(pdf_path)
            metadata = doc.metadata
            
            result = DocumentMetadata(
                num_pages=len(doc),
                title=metadata.get("title"),
                author=metadata.get("author"),
                is_image_based=False,  # Would need OCR check
                file_size=0,  # Could add os.path.getsize
                creation_date=metadata.get("creationDate")
            )
            
            doc.close()
            return result
            
        except Exception as e:
            logger.error(f"Failed to extract PDF metadata: {e}")
            raise
    
    async def create_overlay_pdf_container_aware(
        self,
        pdf_path: str,
        translations: List[Tuple[TextBox, str]],  # Changed from TextBlock to TextBox
        output_path: str,
        source_lang: str,
        target_lang: str
    ) -> str:
        """
        Create translated PDF respecting container boundaries.
        Uses container constraints to fit translations properly.
        
        Args:
            pdf_path: Original PDF path
            translations: List of (TextBox, translated_text) tuples
            output_path: Output PDF path
            source_lang: Source language code
            target_lang: Target language code
            
        Returns:
            Path to created PDF
        """
        try:
            doc = fitz.open(pdf_path)
            
            # Group translations by page for batched processing
            redactions_by_page = {}
            for text_block, translated in translations:
                page_num = text_block.page_num
                if page_num not in redactions_by_page:
                    redactions_by_page[page_num] = []
                redactions_by_page[page_num].append((text_block, translated))
            
            # STEP 1: Batch all redactions by page (remove original text)
            for page_num, page_translations in redactions_by_page.items():
                page = doc[page_num]
                
                for text_block, _ in page_translations:
                    rect = fitz.Rect(
                        text_block.x,
                        text_block.y,
                        text_block.x + text_block.width,
                        text_block.y + text_block.height
                    )
                    # Add redaction annotation (marks area for removal)
                    page.add_redact_annot(rect)
                
                # Apply all redactions for this page at once
                page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE)
                logger.info(f"Applied {len(page_translations)} redactions on page {page_num}")
            
            # STEP 2: Insert all translations with container-aware sizing
            for idx, (text_box, translated) in enumerate(translations):  # Added idx for debugging
                page = doc[text_box.page_num]
                
                # DEBUG: Log container and translation details for ability scores
                ability_keywords = ["STRENGTH", "DEXTERITY", "CONSTITUTION", "INTELLIGENCE", "WISDOM", "CHARISMA"]
                for keyword in ability_keywords:
                    if keyword in text_box.original_text:
                        first_word = translated.split()[0] if translated else ""
                        logger.info(f"RENDERING Index {idx}: {text_box.box_id} ({keyword}) at ({text_box.x:.1f}, {text_box.y:.1f}) -> '{first_word}'")
                        break
                
                # DEBUG: Draw red border around detected container
                debug_rect = fitz.Rect(
                    text_box.x,
                    text_box.y,
                    text_box.x + text_box.width,
                    text_box.y + text_box.height
                )
                page.draw_rect(debug_rect, color=(1, 0, 0), width=2)
                
                # Use container dimensions for constraints
                available_width = text_box.width - 4  # 2px padding + 2px border
                available_height = text_box.height - 2
                
                #Try rich text if styled segments are available
                if text_box.styled_segments and len(text_box.styled_segments) > 0:
                    logger.info(f"Using rich text for container with {len(text_box.styled_segments)} segments")
                    logger.info(f"Container rect: ({text_box.x}, {text_box.y}, {text_box.width}, {text_box.height})")
                    
                    # Use the already-translated text, split it proportionally among segments
                    # DO NOT re-translate here - use the 'translated' parameter!
                    from backend.services.llm_service import LLMService
                    llm_service = LLMService()
                    translator = SegmentTranslator(llm_service)
                    
                    # Split the already-translated text among the original segments
                    translated_segments = translator._split_proportionally(
                        translated,  # Use the pre-translated text!
                        text_box.styled_segments
                    )
                    
                    if translated_segments and len(translated_segments) == len(text_box.styled_segments):
                        # Pair translated text with original styles
                        styled_pairs = [
                            (trans_text, original_style)
                            for trans_text, original_style in zip(translated_segments, text_box.styled_segments)
                        ]
                        
                        # Apply rich text
                        rect = fitz.Rect(
                            text_box.x,
                            text_box.y,
                            text_box.x + text_box.width,
                            text_box.y + text_box.height
                        )
                        
                        success = apply_rich_text(page, rect, styled_pairs)
                        
                        if success:
                            logger.info("Rich text applied successfully")
                            continue  # Skip to next container
                        else:
                            logger.warning("Rich text failed, falling back to plain text")
                
                # Fallback: Plain text insertion
                # Calculate font size that fits the container
                font_size = self._calculate_container_aware_font_size(
                    translated,
                    text_box.font_size,
                    available_width,
                    available_height,
                    text_box.width,  # max_chars_per_line calculation
                    text_box.height  # max_lines calculation
                )
                
                # Try to insert text
                rect = fitz.Rect(
                    text_box.x + 3,
                    text_box.y + 1,
                    text_box.x + text_box.width - 3,
                    text_box.y + text_box.height - 1
                )
                
                # Try to insert with calculated font size
                try:
                    result = page.insert_textbox(
                        rect,
                        translated,
                        fontsize=font_size,
                        fontname="helv",
                        color=text_box.text_color,
                        align=0
                    )
                except:
                    result = page.insert_textbox(
                        rect,
                        translated,
                        fontsize=font_size,
                        fontname="tiro",
                        color=text_box.text_color,
                        align=0
                    )
                
                # If it doesn't fit, try progressively smaller fonts
                attempt = 0
                while result < 0 and attempt < 5:
                    font_size = font_size * 0.85  # Reduce by 15%
                    if font_size < 4.0:  # Minimum readable size
                        break
                    
                    try:
                        result = page.insert_textbox(
                            rect,
                            translated,
                            fontsize=font_size,
                            fontname="helv",
                            color=text_box.text_color,
                            align=0
                        )
                    except:
                        result = page.insert_textbox(
                            rect,
                            translated,
                            fontsize=font_size,
                            fontname="tiro",
                            color=text_box.text_color,
                            align=0
                        )
                    attempt += 1
                
                if result < 0:
                    logger.warning(
                        f"Could not fit '{translated[:30]}...' in container "
                        f"{text_box.width:.0f}x{text_box.height:.0f}px on page {text_box.page_num} "
                        f"even after {attempt} attempts"
                    )
                else:
                    if attempt > 0:
                        logger.info(
                            f"Fit text in container after {attempt} font reductions (final size: {font_size:.1f}pt)"
                        )
            
            # Save the modified PDF
            doc.save(output_path, garbage=4, deflate=True)
            doc.close()
            
            logger.info(f"Created translated PDF: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to create overlay PDF: {e}")
            raise
    
    def _calculate_container_aware_font_size(
        self,
        text: str,
        base_font_size: float,
        available_width: float,
        available_height: float,
        container_width: float,
        container_height: float
    ) -> float:
        """
        Calculate font size that fits within container constraints.
        
        Args:
            text: Text to fit
            base_font_size: Original font size
            available_width: Available width (with padding removed)
            available_height: Available height (with padding removed)
            container_width: Full container width
            container_height: Full container height
            
        Returns:
            Calculated font size
        """
        text_len = len(text)
        if text_len == 0:
            return base_font_size
        
        # Calculate constraints
        avg_char_width = 0.53  # Proportional to font size
        line_height_multiplier = 1.2
        
        # Width-based sizing
        width_based_size = available_width / (text_len * avg_char_width)
        
        # Height-based sizing (allowing for multi-line)
        # Estimate how many lines we might need
        max_chars_per_line = int(container_width / (base_font_size * avg_char_width))
        if max_chars_per_line > 0:
            estimated_lines = (text_len / max_chars_per_line) + 1
        else:
            estimated_lines = 1
        
        height_per_line = available_height / max(estimated_lines, 1)
        height_based_size = height_per_line / line_height_multiplier
        
        # Take the smaller of width and height constraints
        calculated_size = min(width_based_size, height_based_size, base_font_size)
        
        # Ensure minimum readability
        final_size = max(calculated_size, 5.0)
        
        return final_size
