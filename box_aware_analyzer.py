"""
Proper box-aware translation system
"""
import fitz
from typing import List, Dict, Tuple
from dataclasses import dataclass, asdict
import json


@dataclass
class TextBox:
    """A box/container with text that needs translation"""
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
    
    # Constraints
    max_chars_per_line: int
    max_lines: int
    max_font_size: float
    min_font_size: float
    
    def to_dict(self):
        return asdict(self)


def find_text_containers(pdf_path: str) -> List[TextBox]:
    """
    Identify actual text containers (boxes) in the PDF
    Not just text bounding boxes, but the drawn rectangles that contain text
    """
    doc = fitz.open(pdf_path)
    text_boxes = []
    
    for page_idx in range(len(doc)):
        page = doc[page_idx]
        page_rect = page.rect
        
        # Get all drawings (rectangles, lines, etc.)
        drawings = page.get_drawings()
        
        # Filter for actual boxes (not borders or decorations)
        potential_boxes = []
        for drawing in drawings:
            rect_coords = drawing.get('rect')
            if not rect_coords:
                continue
            
            r = fitz.Rect(rect_coords)
            
            # Filter criteria:
            # - Not the full page
            # - Minimum size to contain text
            # - Not tiny decorations
            is_full_page = (r.width > page_rect.width * 0.9 and r.height > page_rect.height * 0.9)
            is_too_small = (r.width < 15 or r.height < 8)
            is_decoration = (r.width < 3 or r.height < 3)
            
            if not is_full_page and not is_too_small and not is_decoration:
                potential_boxes.append(r)
        
        print(f"Page {page_idx}: Found {len(potential_boxes)} potential text containers")
        
        # Get all text with positioning
        text_dict = page.get_text('dict')
        
        # For each potential box, find text inside it
        for box_idx, box_rect in enumerate(potential_boxes[:50]):  # Limit for now
            # Find all text spans inside this box
            text_inside = []
            font_info = None
            
            for block in text_dict['blocks']:
                if block.get('type') != 0:  # Not text
                    continue
                
                for line in block.get('lines', []):
                    line_rect = fitz.Rect(line['bbox'])
                    
                    # Check if line is inside or significantly overlaps with box
                    if box_rect.contains(line_rect) or box_rect.intersects(line_rect):
                        for span in line.get('spans', []):
                            text_inside.append(span['text'])
                            
                            # Get font info from first span
                            if not font_info:
                                font_info = {
                                    'font': span.get('font', 'Helvetica'),
                                    'size': span.get('size', 10),
                                    'color': span.get('color', 0),
                                    'flags': span.get('flags', 0)
                                }
            
            if text_inside:
                full_text = ' '.join(text_inside).strip()
                
                # Calculate constraints
                font_size = font_info['size'] if font_info else 10
                avg_char_width = font_size * 0.53
                line_height = font_size * 1.2
                
                max_chars_line = int(box_rect.width / avg_char_width)
                max_lines = int(box_rect.height / line_height)
                
                # Detect background color
                center_x = (box_rect.x0 + box_rect.x1) / 2
                center_y = (box_rect.y0 + box_rect.y1) / 2
                try:
                    sample_rect = fitz.Rect(center_x - 2, center_y - 2, center_x + 2, center_y + 2)
                    pix = page.get_pixmap(clip=sample_rect)
                    # Sample center pixel
                    if pix.width > 0 and pix.height > 0:
                        pixel = pix.pixel(pix.width // 2, pix.height // 2)
                        bg_color = (pixel[0] / 255.0, pixel[1] / 255.0, pixel[2] / 255.0)
                    else:
                        bg_color = (1.0, 1.0, 1.0)
                except:
                    bg_color = (1.0, 1.0, 1.0)
                
                # Extract text color
                if font_info:
                    color_int = font_info['color']
                    text_color = (
                        ((color_int >> 16) & 0xFF) / 255.0,
                        ((color_int >> 8) & 0xFF) / 255.0,
                        (color_int & 0xFF) / 255.0
                    )
                else:
                    text_color = (0, 0, 0)
                
                # Detect bold/italic
                font_name = font_info['font'] if font_info else ''
                font_lower = font_name.lower()
                is_bold = 'bold' in font_lower
                is_italic = 'italic' in font_lower or 'oblique' in font_lower
                
                text_box = TextBox(
                    box_id=f"p{page_idx}_b{box_idx}",
                    page_num=page_idx,
                    x=box_rect.x0,
                    y=box_rect.y0,
                    width=box_rect.width,
                    height=box_rect.height,
                    original_text=full_text,
                    font_size=font_size,
                    font_name=font_name,
                    is_bold=is_bold,
                    is_italic=is_italic,
                    text_color=text_color,
                    background_color=bg_color,
                    max_chars_per_line=max_chars_line,
                    max_lines=max_lines,
                    max_font_size=font_size,
                    min_font_size=max(5.0, font_size * 0.5)
                )
                
                text_boxes.append(text_box)
                
                if box_idx < 10:  # Show first 10
                    print(f"  Box {box_idx}: {box_rect.width:.0f}x{box_rect.height:.0f} at ({box_rect.x0:.0f},{box_rect.y0:.0f})")
                    print(f"    Text ({len(full_text)} chars): {full_text[:50]}")
                    print(f"    Constraints: {max_chars_line} chars/line, {max_lines} lines, font {font_size:.1f}pt")
    
    doc.close()
    return text_boxes


if __name__ == "__main__":
    print("=== BOX-AWARE DOCUMENT ANALYSIS ===\n")
    
    boxes = find_text_containers('test_dnd_sheet.pdf')
    
    print(f"\n\nTotal text boxes identified: {len(boxes)}")
    print(f"\nSaving to analysis_output.json...")
    
    # Save for review
    with open('analysis_output.json', 'w', encoding='utf-8') as f:
        json.dump([box.to_dict() for box in boxes], f, indent=2, ensure_ascii=False)
    
    print("Done!")
