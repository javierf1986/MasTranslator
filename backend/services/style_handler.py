"""
Enhanced PDF Processor with Style Preservation and Rich Text Layout
"""
import fitz
from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass

from backend.models.schemas import TextBlock
from backend.utils.logger import logger


@dataclass
class StyledSegment:
    """Text segment with its styling"""
    text: str
    font_size: float
    font_name: str
    is_bold: bool
    is_italic: bool
    color: Tuple[float, float, float]
    original_y: float = 0.0  # Y-position in original PDF


@dataclass
class TextPlacement:
    """Instructions for placing text at specific position"""
    text: str
    x: float
    y: float
    font_name: str
    font_size: float
    color: Tuple[float, float, float]


def extract_styled_segments(spans_in_container: List[Dict]) -> List[StyledSegment]:
    """
    Extract text segments grouped by style.
    Adjacent spans with same style are merged, preserving original layout.
    """
    if not spans_in_container:
        return []
    
    segments = []
    current_segment = None
    seen_texts = set()  # Track (text, y_pos, font_size) to avoid duplicates
    previous_y = None
    
    for span in spans_in_container:
        text = span["text"]
        y_pos = span["y"]
        font_name = span["font_name"]
        font_size = span["font_size"]
        
        # Skip duplicates (same text at same Y position with same size)
        text_key = (text.strip(), round(y_pos, 1), round(font_size, 1))
        if text_key in seen_texts:
            logger.debug(f"Skipping duplicate: {text[:30]}...")
            continue
        seen_texts.add(text_key)
        
        # Detect bold/italic from font name (extended detection)
        font_lower = font_name.lower()
        is_bold = any(keyword in font_lower for keyword in ["bold", "semibold", "smbd", "heavy", "black"])
        is_italic = any(keyword in font_lower for keyword in ["italic", "oblique", "ital"])
        
        # Convert color int to RGB tuple
        color_int = span["color"]
        r = (color_int >> 16) & 0xFF
        g = (color_int >> 8) & 0xFF
        b = color_int & 0xFF
        color = (r / 255.0, g / 255.0, b / 255.0)
        
        # Check if this is on a new line (Y position changed by more than 2px)
        is_new_line = previous_y is not None and abs(y_pos - previous_y) > 2.0
        
        # Check if we should continue current segment or start new one
        if current_segment is None:
            current_segment = StyledSegment(
                text=text,
                font_size=font_size,
                font_name=font_name,
                is_bold=is_bold,
                is_italic=is_italic,
                color=color,
                original_y=y_pos
            )
            previous_y = y_pos
        elif (is_new_line or 
              abs(current_segment.font_size - font_size) > 0.5 or
              current_segment.is_bold != is_bold or
              current_segment.is_italic != is_italic):
            # Different line or different style, save current and start new
            segments.append(current_segment)
            current_segment = StyledSegment(
                text=text,
                font_size=font_size,
                font_name=font_name,
                is_bold=is_bold,
                is_italic=is_italic,
                color=color,
                original_y=y_pos
            )
            previous_y = y_pos
        else:
            # Same line and same style, append to current segment
            current_segment.text += " " + text
    
    # Don't forget the last segment
    if current_segment:
        segments.append(current_segment)
    
    return segments


class RichTextLayout:
    """Calculates positions for rich text with mixed styles"""
    
    def __init__(self, rect: fitz.Rect, line_spacing: float = 1.2):
        self.rect = rect
        self.line_spacing = line_spacing
        self.padding = 3
    
    def calculate_placements(
        self,
        segments: List[Tuple[str, StyledSegment]]
    ) -> List[TextPlacement]:
        """
        Calculate position for each text segment with word wrapping.
        
        Args:
            segments: List of (translated_text, original_style) tuples
            
        Returns:
            List of TextPlacement objects
        """
        placements = []
        
        current_x = self.rect.x0 + self.padding
        current_y = self.rect.y0 + self.padding
        
        # Find max font size for initial baseline
        if segments:
            first_font_size = segments[0][1].font_size
            current_y += first_font_size
        
        max_x = self.rect.x1 - self.padding
        max_y = self.rect.y1 - self.padding
        
        # Track previous segment's Y position to preserve layout
        previous_original_y = segments[0][1].original_y if segments else 0
        
        for text, style in segments:
            if not text.strip():
                continue
            
            # Check if this segment was on a different line in original
            # If Y position changed by >2px, force a new line
            if abs(style.original_y - previous_original_y) > 2.0:
                current_x = self.rect.x0 + self.padding
                current_y += style.font_size * self.line_spacing
                logger.debug(f"New line detected: Y changed from {previous_original_y:.1f} to {style.original_y:.1f}")
            
            previous_original_y = style.original_y
            
            # Get PyMuPDF font name
            font_name = self._get_pymupdf_font(style)
            
            # Handle newlines in text
            lines = text.split('\n')
            
            for line_idx, line in enumerate(lines):
                if line_idx > 0:
                    # Move to next line
                    current_x = self.rect.x0 + self.padding
                    current_y += style.font_size * self.line_spacing
                
                if not line.strip():
                    continue
                
                # Word-wrap this line if needed
                words = line.split(' ')
                current_line_words = []
                
                for word in words:
                    if not word:
                        continue
                    
                    # Build test line with this word
                    test_line = ' '.join(current_line_words + [word])
                    
                    try:
                        test_width = fitz.get_text_length(
                            test_line,
                            fontname=font_name,
                            fontsize=style.font_size
                        )
                    except:
                        test_width = len(test_line) * style.font_size * 0.53
                    
                    available_width = max_x - current_x
                    
                    # Check if adding this word would exceed width
                    if test_width > available_width and current_line_words:
                        # Place current line
                        line_text = ' '.join(current_line_words)
                        
                        if current_y > max_y:
                            logger.warning("Text exceeds vertical bounds, truncating")
                            return placements
                        
                        placements.append(TextPlacement(
                            text=line_text,
                            x=current_x,
                            y=current_y,
                            font_name=font_name,
                            font_size=style.font_size,
                            color=style.color
                        ))
                        
                        # Move to next line
                        current_x = self.rect.x0 + self.padding
                        current_y += style.font_size * self.line_spacing
                        current_line_words = [word]
                    else:
                        current_line_words.append(word)
                
                # Place remaining words
                if current_line_words:
                    line_text = ' '.join(current_line_words)
                    
                    if current_y > max_y:
                        logger.warning("Text exceeds vertical bounds, truncating")
                        return placements
                    
                    try:
                        line_width = fitz.get_text_length(
                            line_text,
                            fontname=font_name,
                            fontsize=style.font_size
                        )
                    except:
                        line_width = len(line_text) * style.font_size * 0.53
                    
                    placements.append(TextPlacement(
                        text=line_text,
                        x=current_x,
                        y=current_y,
                        font_name=font_name,
                        font_size=style.font_size,
                        color=style.color
                    ))
                    
                    # Update position for next segment
                    current_x += line_width
                    
                    # Add space between segments if on same line
                    if current_x < max_x:
                        try:
                            space_width = fitz.get_text_length(
                                " ",
                                fontname=font_name,
                                fontsize=style.font_size
                            )
                        except:
                            space_width = style.font_size * 0.3
                        
                        current_x += space_width
                        
                        # If space pushes us over, wrap to next line
                        if current_x >= max_x:
                            current_x = self.rect.x0 + self.padding
                            current_y += style.font_size * self.line_spacing
        
        return placements
    
    def _get_pymupdf_font(self, style: StyledSegment) -> str:
        """Map style to PyMuPDF font name"""
        # PyMuPDF uses these specific font names for built-in fonts
        if style.is_bold and style.is_italic:
            return "Helvetica-BoldOblique"
        elif style.is_bold:
            return "Helvetica-Bold"
        elif style.is_italic:
            return "Helvetica-Oblique"
        else:
            return "Helvetica"


def apply_rich_text(
    page: fitz.Page,
    rect: fitz.Rect,
    segments: List[Tuple[str, StyledSegment]],
    line_spacing: float = 1.2
) -> bool:
    """
    Apply rich text with mixed styles to PDF page.
    
    Args:
        page: PDF page
        rect: Rectangle bounds
        segments: List of (translated_text, original_style) tuples
        line_spacing: Line spacing multiplier
        
    Returns:
        True if successful, False otherwise
    """
    try:
        logger.info(f"Applying rich text: {len(segments)} segments in rect {rect}")
        logger.info(f"Box dimensions: {rect.width:.1f}x{rect.height:.1f}px")
        
        layout = RichTextLayout(rect, line_spacing)
        placements = layout.calculate_placements(segments)
        
        logger.info(f"Calculated {len(placements)} text placements")
        
        if not placements:
            logger.warning("No placements calculated")
            return False
        
        # Verify all placements are within bounds
        out_of_bounds = False
        for placement in placements:
            if placement.x < rect.x0 or placement.x > rect.x1:
                logger.warning(f"Placement X out of bounds: {placement.x:.1f} not in [{rect.x0:.1f}, {rect.x1:.1f}]")
                out_of_bounds = True
            if placement.y < rect.y0 or placement.y > rect.y1:
                logger.warning(f"Placement Y out of bounds: {placement.y:.1f} not in [{rect.y0:.1f}, {rect.y1:.1f}]")
                out_of_bounds = True
        
        if out_of_bounds:
            logger.error("Text placements exceed container bounds, aborting rich text")
            return False
        
        # Apply each placement
        for i, placement in enumerate(placements):
            point = fitz.Point(placement.x, placement.y)
            
            if i < 3:  # Log first 3 placements
                logger.info(f"  Placement {i}: '{placement.text[:30]}...' at ({placement.x:.1f}, {placement.y:.1f}) "
                            f"{placement.font_size}pt {placement.font_name}")
            
            try:
                page.insert_text(
                    point,
                    placement.text,
                    fontname=placement.font_name,
                    fontsize=placement.font_size,
                    color=placement.color
                )
            except Exception as e:
                logger.warning(f"Font '{placement.font_name}' failed: {e}, trying Helvetica")
                # Try with fallback font
                try:
                    page.insert_text(
                        point,
                        placement.text,
                        fontname="Helvetica",
                        fontsize=placement.font_size,
                        color=placement.color
                    )
                except Exception as e2:
                    logger.error(f"Failed to insert text segment: {e2}")
                    return False
        
        logger.info("Rich text applied successfully")
        return True
        
    except Exception as e:
        logger.error(f"Rich text application failed: {e}")
        return False
