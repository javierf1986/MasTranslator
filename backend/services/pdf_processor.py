"""
PDF Processing Service
Handles PDF parsing, text extraction, and manipulation
"""
import fitz  # PyMuPDF
from typing import List, Tuple, Dict, Optional
import os
from pathlib import Path

from backend.models.schemas import TextBlock, DocumentMetadata
from backend.utils.logger import logger


class PDFProcessor:
    """Service for PDF processing operations"""
    
    def __init__(self):
        self.dpi = 300  # For image rendering
    
    def extract_metadata(self, pdf_path: str) -> DocumentMetadata:
        """
        Extract PDF metadata
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            DocumentMetadata object
        """
        try:
            doc = fitz.open(pdf_path)
            metadata = doc.metadata
            
            # Check if PDF is image-based (scanned)
            is_image_based = self._is_image_based_pdf(doc)
            
            result = DocumentMetadata(
                num_pages=len(doc),
                title=metadata.get("title"),
                author=metadata.get("author"),
                is_image_based=is_image_based,
                file_size=os.path.getsize(pdf_path),
                creation_date=metadata.get("creationDate")
            )
            
            doc.close()
            return result
            
        except Exception as e:
            logger.error(f"Failed to extract PDF metadata: {e}")
            raise
    
    def extract_text_blocks(
        self,
        pdf_path: str,
        page_num: Optional[int] = None
    ) -> List[TextBlock]:
        """
        Extract text blocks with positions from PDF
        
        Args:
            pdf_path: Path to PDF file
            page_num: Optional specific page number (0-indexed)
            
        Returns:
            List of TextBlock objects
        """
        try:
            doc = fitz.open(pdf_path)
            text_blocks = []
            
            pages = [page_num] if page_num is not None else range(len(doc))
            
            for page_idx in pages:
                page = doc[page_idx]
                
                # Extract text at LINE level for better granularity in dense layouts
                blocks = page.get_text("dict")["blocks"]
                
                for block in blocks:
                    if block.get("type") == 0:  # Text block
                        # Process each LINE separately to avoid overlaps
                        for line in block.get("lines", []):
                            line_bbox = line["bbox"]
                            line_text = []
                            font_name = None
                            font_size = None
                            text_color = None
                            is_bold = False
                            is_italic = False
                            
                            # Extract spans in this line
                            for span in line.get("spans", []):
                                line_text.append(span["text"])
                                
                                # Get font info from first span
                                if not font_name:
                                    font_name = span.get("font", "")
                                if not font_size:
                                    font_size = span.get("size")
                                
                                # Extract text color (RGB)
                                if not text_color and "color" in span:
                                    color_int = span["color"]
                                    r = ((color_int >> 16) & 0xFF) / 255.0
                                    g = ((color_int >> 8) & 0xFF) / 255.0
                                    b = (color_int & 0xFF) / 255.0
                                    text_color = (r, g, b)
                                
                                # Detect bold/italic from font name
                                font_lower = font_name.lower() if font_name else ""
                                if "bold" in font_lower:
                                    is_bold = True
                                if "italic" in font_lower or "oblique" in font_lower:
                                    is_italic = True
                            
                            text = " ".join(line_text).strip()
                            
                            # Detect background color at text position
                            background_color = self._detect_background_color(page, line_bbox)
                            
                            # Detect alignment based on line position
                            line_width = line_bbox[2] - line_bbox[0]
                            page_width = page.rect.width
                            x_center = (line_bbox[0] + line_bbox[2]) / 2
                            page_center = page_width / 2
                            
                            alignment = "left"
                            if abs(x_center - page_center) < 20:
                                alignment = "center"
                            elif line_bbox[2] > page_width - 50:
                                alignment = "right"
                            
                            # Filter out junk text
                            if text and self._is_valid_text_block(text):
                                text_blocks.append(TextBlock(
                                    text=text,
                                    x=line_bbox[0],
                                    y=line_bbox[1],
                                    width=line_bbox[2] - line_bbox[0],
                                    height=line_bbox[3] - line_bbox[1],
                                    font_name=font_name,
                                    font_size=font_size,
                                    page_num=page_idx,
                                    text_color=text_color or (0, 0, 0),
                                    is_bold=is_bold,
                                    is_italic=is_italic,
                                    alignment=alignment,
                                    background_color=background_color
                                ))
            
            doc.close()
            
            # Deduplicate nearby identical or very similar text
            text_blocks = self._deduplicate_text_blocks(text_blocks)
            
            logger.info(f"Extracted {len(text_blocks)} text blocks from PDF")
            return text_blocks
            
        except Exception as e:
            logger.error(f"Failed to extract text blocks: {e}")
            raise
    
    def _deduplicate_text_blocks(self, blocks: List[TextBlock]) -> List[TextBlock]:
        """
        Remove duplicate or very similar text blocks that are close together
        """
        if not blocks:
            return blocks
        
        deduplicated = []
        used_positions = set()
        
        # Sort by page and position
        sorted_blocks = sorted(blocks, key=lambda b: (b.page_num, b.y, b.x))
        
        for block in sorted_blocks:
            # Create a position key (rounded to 3px grid to catch near-duplicates)
            pos_key = (block.page_num, int(block.x // 3), int(block.y // 3))
            
            # Skip if we've already processed text at this position
            if pos_key in used_positions:
                continue
            
            # Skip only truly tiny blocks - be permissive to capture single words
            # Only skip if BOTH dimensions are tiny, or if original font was unreadable
            if block.height < 5 and block.width < 8:
                logger.debug(f"Skipping tiny block ({block.width:.0f}x{block.height:.0f}): '{block.text[:30]}'")
                continue
            
            # Skip if original font size indicates unreadable text
            if block.font_size and block.font_size < 4:
                logger.debug(f"Skipping unreadable font ({block.font_size:.1f}pt): '{block.text[:30]}'")
                continue
            
            deduplicated.append(block)
            used_positions.add(pos_key)
        
        logger.info(f"Deduplicated: {len(blocks)} -> {len(deduplicated)} blocks")
        return deduplicated
    
    def _is_valid_text_block(self, text: str) -> bool:
        """
        Filter out junk text blocks that shouldn't be translated
        """
        text_clean = text.strip()
        
        # Skip empty or very short text
        if len(text_clean) < 2:
            return False
        
        # Skip if mostly repeating characters (like "swswswsw")
        unique_chars = len(set(text_clean.replace('\n', '').replace(' ', '').replace('\t', '')))
        if unique_chars < 3:
            return False
        
        # Skip if mostly special characters or symbols
        alphanumeric_count = sum(c.isalnum() or c.isspace() for c in text_clean)
        if alphanumeric_count == 0:
            return False
        
        # Skip pure numbers (but allow text with numbers like "1d6")
        if text_clean.replace('\n', '').replace(' ', '').replace('+', '').replace('-', '').replace('.', '').isdigit():
            return False
        
        # Skip common form field markers that are just formatting
        junk_patterns = ['@@@@', '____', '....']
        if any(pattern in text_clean for pattern in junk_patterns):
            return False
        
        # Must have at least some actual letters
        letter_count = sum(c.isalpha() for c in text_clean)
        if letter_count < 2:
            return False
        
        return True
    
    def _detect_background_color(self, page, bbox: tuple) -> tuple:
        """
        Detect the background color at a given position
        
        Args:
            page: PyMuPDF page object
            bbox: Bounding box (x0, y0, x1, y1)
            
        Returns:
            RGB tuple (r, g, b) in 0-1 range
        """
        try:
            # Sample a small area in the center of the bounding box
            center_x = (bbox[0] + bbox[2]) / 2
            center_y = (bbox[1] + bbox[3]) / 2
            
            # Create a small clip area (5x5 pixels) around the center
            sample_size = 5
            clip = fitz.Rect(
                center_x - sample_size/2,
                center_y - sample_size/2,
                center_x + sample_size/2,
                center_y + sample_size/2
            )
            
            # Render the area as an image
            pix = page.get_pixmap(clip=clip, alpha=False)
            
            # Get average color from the pixmap
            samples = pix.samples
            if len(samples) > 0:
                # Average RGB values
                total_pixels = len(samples) // 3
                if total_pixels > 0:
                    r = sum(samples[i] for i in range(0, len(samples), 3)) / total_pixels / 255.0
                    g = sum(samples[i] for i in range(1, len(samples), 3)) / total_pixels / 255.0
                    b = sum(samples[i] for i in range(2, len(samples), 3)) / total_pixels / 255.0
                    return (r, g, b)
            
            # Default to white if detection fails
            return (1.0, 1.0, 1.0)
            
        except Exception as e:
            logger.warning(f"Failed to detect background color: {e}")
            return (1.0, 1.0, 1.0)  # Default to white
    
    def _get_contrast_ratio(self, color1: tuple, color2: tuple) -> float:
        """
        Calculate contrast ratio between two RGB colors
        
        Args:
            color1: RGB tuple (r, g, b) in 0-1 range
            color2: RGB tuple (r, g, b) in 0-1 range
            
        Returns:
            Contrast ratio (1-21)
        """
        def luminance(rgb):
            # Calculate relative luminance
            r, g, b = rgb
            r = r / 12.92 if r <= 0.03928 else ((r + 0.055) / 1.055) ** 2.4
            g = g / 12.92 if g <= 0.03928 else ((g + 0.055) / 1.055) ** 2.4
            b = b / 12.92 if b <= 0.03928 else ((b + 0.055) / 1.055) ** 2.4
            return 0.2126 * r + 0.7152 * g + 0.0722 * b
        
        l1 = luminance(color1)
        l2 = luminance(color2)
        
        lighter = max(l1, l2)
        darker = min(l1, l2)
        
        return (lighter + 0.05) / (darker + 0.05)
    
    def _choose_overlay_color(self, background: tuple, original_text_color: tuple) -> tuple:
        """
        Choose an overlay background color that preserves readability
        
        Args:
            background: Background RGB (r, g, b) 0-1
            original_text_color: Original text RGB (r, g, b) 0-1
            
        Returns:
            Overlay RGB color (r, g, b) 0-1
        """
        # Calculate brightness of background
        bg_brightness = (background[0] + background[1] + background[2]) / 3
        
        # If background is very light (white-ish), use light gray
        if bg_brightness > 0.9:
            return (0.95, 0.95, 0.95)  # Very light gray
        
        # If background is very dark, use dark gray
        elif bg_brightness < 0.3:
            return (0.15, 0.15, 0.15)  # Very dark gray
        
        # For colored backgrounds, slightly darken or lighten
        elif bg_brightness > 0.5:
            # Light background - make slightly darker
            return (
                max(0, background[0] - 0.05),
                max(0, background[1] - 0.05),
                max(0, background[2] - 0.05)
            )
        else:
            # Dark background - make slightly lighter
            return (
                min(1, background[0] + 0.05),
                min(1, background[1] + 0.05),
                min(1, background[2] + 0.05)
            )
    
    def _merge_nearby_blocks(self, blocks: List[TextBlock]) -> List[TextBlock]:
        """
        Merge text blocks that are close together on the same line
        This helps with better translation context
        """
        if not blocks:
            return blocks
        
        # Group by page
        pages = {}
        for block in blocks:
            if block.page_num not in pages:
                pages[block.page_num] = []
            pages[block.page_num].append(block)
        
        merged_blocks = []
        
        for page_num, page_blocks in pages.items():
            # Sort by y-position, then x-position
            page_blocks.sort(key=lambda b: (b.y, b.x))
            
            i = 0
            while i < len(page_blocks):
                current = page_blocks[i]
                
                # Look for nearby blocks on the same line
                blocks_to_merge = [current]
                j = i + 1
                
                while j < len(page_blocks):
                    next_block = page_blocks[j]
                    
                    # Check if on same line (y-position within 5 pixels)
                    y_diff = abs(next_block.y - current.y)
                    # Check if close horizontally (within 30 pixels)
                    x_gap = next_block.x - (current.x + current.width)
                    
                    if y_diff < 8 and 0 < x_gap < 40:
                        # Merge this block
                        blocks_to_merge.append(next_block)
                        # Update current to extend the range
                        current = next_block
                        j += 1
                    else:
                        break
                
                # Create merged block if we found multiple blocks
                if len(blocks_to_merge) > 1:
                    merged_text = " ".join(b.text for b in blocks_to_merge)
                    first = blocks_to_merge[0]
                    last = blocks_to_merge[-1]
                    
                    merged_block = TextBlock(
                        text=merged_text,
                        x=first.x,
                        y=first.y,
                        width=(last.x + last.width) - first.x,
                        height=max(b.height for b in blocks_to_merge),
                        font_name=first.font_name,
                        font_size=first.font_size,
                        page_num=page_num,
                        text_color=first.text_color,
                        is_bold=first.is_bold,
                        is_italic=first.is_italic,
                        alignment=first.alignment,
                        background_color=first.background_color
                    )
                    merged_blocks.append(merged_block)
                    i = j
                else:
                    merged_blocks.append(current)
                    i += 1
        
        return merged_blocks
    
    def render_page_as_image(
        self,
        pdf_path: str,
        page_num: int,
        output_path: str
    ) -> str:
        """
        Render a PDF page as an image for OCR
        
        Args:
            pdf_path: Path to PDF file
            page_num: Page number (0-indexed)
            output_path: Path to save image
            
        Returns:
            Path to rendered image
        """
        try:
            doc = fitz.open(pdf_path)
            page = doc[page_num]
            
            # Render at high DPI for better OCR
            mat = fitz.Matrix(self.dpi / 72, self.dpi / 72)
            pix = page.get_pixmap(matrix=mat)
            
            pix.save(output_path)
            doc.close()
            
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to render page as image: {e}")
            raise
    
    def create_overlay_pdf(
        self,
        original_pdf_path: str,
        output_pdf_path: str,
        translations: List[Dict]
    ) -> str:
        """
        Create a new PDF with translated text overlaid on original
        
        Args:
            original_pdf_path: Path to original PDF
            output_pdf_path: Path for output PDF
            translations: List of dicts with 'block' and 'translated_text'
            
        Returns:
            Path to output PDF
        """
        try:
            doc = fitz.open(original_pdf_path)
            
            logger.info(f"Creating overlay for {len(translations)} translations")
            
            # STEP 1: Add all redaction annotations first (batch them by page)
            redactions_by_page = {}
            for trans in translations:
                block: TextBlock = trans["block"]
                if block.page_num not in redactions_by_page:
                    redactions_by_page[block.page_num] = []
                redactions_by_page[block.page_num].append(trans)
            
            # Apply redactions page by page
            for page_num, page_translations in redactions_by_page.items():
                page = doc[page_num]
                for trans in page_translations:
                    block = trans["block"]
                    rect = fitz.Rect(block.x, block.y, block.x + block.width, block.y + block.height)
                    page.add_redact_annot(rect)
                # Apply all redactions for this page at once
                page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE)
                logger.info(f"Removed {len(page_translations)} original text blocks from page {page_num}")
            
            # STEP 2: Insert all translations
            for trans in translations:
                block: TextBlock = trans["block"]
                translated_text: str = trans["translated_text"]
                
                logger.info(f"Inserting: Page {block.page_num}, Text: '{translated_text[:50]}'...")
                
                page = doc[block.page_num]
                
                # Create rectangle for text placement
                rect = fitz.Rect(
                    block.x,
                    block.y,
                    block.x + block.width,
                    block.y + block.height
                )
                
                # Determine text color - use black for light backgrounds, white for dark
                background_color = block.background_color or (1.0, 1.0, 1.0)
                bg_brightness = sum(background_color) / 3
                if bg_brightness > 0.5:
                    text_color = (0, 0, 0)  # Black on light
                else:
                    text_color = (1, 1, 1)  # White on dark
                
                # Use clean universal font (like reference uses NotoSans)
                # Helvetica is universally available in PDFs
                if block.is_bold:
                    fontname = "Helvetica-Bold"
                elif block.is_italic:
                    fontname = "Helvetica-Oblique"
                else:
                    fontname = "Helvetica"
                
                # Calculate font size based on text length ratio
                original_len = len(block.text.strip())
                translated_len = len(translated_text.strip())
                
                # Start with original font size
                base_size = block.font_size if block.font_size and block.font_size > 5 else 10
                
                # Calculate size based on available space and text length
                # Average character width in Helvetica is ~0.5-0.55 of font size
                avg_char_width = 0.53
                available_width = block.width - 1
                available_height = block.height - 1
                
                # Calculate font size that fits the width
                if translated_len > 0 and available_width > 0:
                    width_based_size = (available_width / (translated_len * avg_char_width))
                else:
                    width_based_size = base_size
                
                # Calculate font size that fits the height (assume single line first)
                height_based_size = available_height * 0.85  # Leave some margin
                
                # Use the smaller of the two constraints
                calculated_size = min(width_based_size, height_based_size, base_size)
                
                # Ensure minimum readability
                final_size = max(calculated_size, 5.0)
                
                logger.debug(f"Size calc: base={base_size:.1f}, width_based={width_based_size:.1f}, height_based={height_based_size:.1f}, final={final_size:.1f}")
                
                # Use full rectangle with minimal padding
                text_rect = fitz.Rect(
                    rect.x0 + 0.5,
                    rect.y0 + 0.5,
                    rect.x1 - 0.5,
                    rect.y1 - 0.5
                )
                
                # Determine alignment
                align = fitz.TEXT_ALIGN_LEFT
                if block.alignment == "center":
                    align = fitz.TEXT_ALIGN_CENTER
                elif block.alignment == "right":
                    align = fitz.TEXT_ALIGN_RIGHT
                
                # Insert translated text (single attempt with calculated size)
                rc = page.insert_textbox(
                    text_rect,
                    translated_text,
                    fontsize=final_size,
                    color=text_color,
                    fontname=fontname,
                    align=align
                )
                
                # If didn't fit, try with more aggressive size reduction
                if rc < 0:
                    smaller_size = final_size * 0.75
                    if smaller_size >= 5.5:
                        rc = page.insert_textbox(
                            text_rect,
                            translated_text,
                            fontsize=smaller_size,
                            color=text_color,
                            fontname=fontname,
                            align=align
                        )
                
                # Last resort: try with even smaller font
                if rc < 0:
                    tiny_size = final_size * 0.6
                    if tiny_size >= 5.0:
                        rc = page.insert_textbox(
                            text_rect,
                            translated_text,
                            fontsize=tiny_size,
                            color=text_color,
                            fontname=fontname,
                            align=align
                        )
                
                if rc < 0:
                    logger.warning(f"Could not fit '{translated_text[:30]}...' in {block.width:.0f}x{block.height:.0f}px box")
            
            # Save the modified PDF
            doc.save(output_pdf_path)
            doc.close()
            
            logger.info(f"Created overlay PDF: {output_pdf_path}")
            return output_pdf_path
            
        except Exception as e:
            logger.error(f"Failed to create overlay PDF: {e}")
            raise
    
    def _is_image_based_pdf(self, doc: fitz.Document) -> bool:
        """
        Determine if PDF is image-based (scanned) or text-based
        
        Args:
            doc: PyMuPDF document object
            
        Returns:
            True if image-based, False if text-based
        """
        # Sample first few pages
        pages_to_check = min(3, len(doc))
        
        for page_num in range(pages_to_check):
            page = doc[page_num]
            text = page.get_text().strip()
            
            # If page has substantial text, it's not purely image-based
            if len(text) > 50:
                return False
        
        # If we get here, pages have minimal text - likely scanned
        return True
    
    def get_page_dimensions(self, pdf_path: str, page_num: int) -> Tuple[float, float]:
        """
        Get dimensions of a PDF page
        
        Args:
            pdf_path: Path to PDF file
            page_num: Page number (0-indexed)
            
        Returns:
            Tuple of (width, height) in points
        """
        try:
            doc = fitz.open(pdf_path)
            page = doc[page_num]
            rect = page.rect
            doc.close()
            return (rect.width, rect.height)
        except Exception as e:
            logger.error(f"Failed to get page dimensions: {e}")
            raise
