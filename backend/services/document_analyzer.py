"""
Document Structure Analyzer
Identifies boxes, containers, and available space for translations
"""
import fitz
from typing import List, Dict, Tuple
from dataclasses import dataclass


@dataclass
class DocumentBox:
    """Represents a box/container in the document"""
    x: float
    y: float
    width: float
    height: float
    page_num: int
    original_text: str
    font_size: float
    font_name: str
    text_color: Tuple[float, float, float]
    background_color: Tuple[float, float, float]
    is_bold: bool
    is_italic: bool
    
    # Calculated constraints
    max_chars: int  # Maximum characters that can fit
    max_font_size: float
    min_font_size: float
    can_wrap: bool  # Can text wrap to multiple lines
    estimated_lines: int  # Number of lines available
    
    
def analyze_document_structure(pdf_path: str) -> List[DocumentBox]:
    """
    Analyze PDF structure to identify boxes and their constraints
    
    Returns list of DocumentBox objects with calculated constraints
    """
    doc = fitz.open(pdf_path)
    boxes = []
    
    for page_idx in range(len(doc)):
        page = doc[page_idx]
        
        # Strategy 1: Look for actual form fields
        widgets = list(page.widgets()) if page.widgets() else []
        if widgets:
            print(f"Found {len(widgets)} form fields on page {page_idx}")
            for widget in widgets:
                # These are actual PDF form fields with defined boxes
                rect = widget.rect
                print(f"  Field: {widget.field_name}, type: {widget.field_type}, rect: {rect}")
        
        # Strategy 2: Look for table structures
        tables = page.find_tables()
        if tables and tables.tables:
            print(f"Found {len(tables.tables)} tables on page {page_idx}")
            for table in tables.tables[:3]:  # First 3 tables
                print(f"  Table bbox: {table.bbox}")
                extracted = table.extract()
                if extracted:
                    for row_idx, row in enumerate(extracted[:2]):  # First 2 rows
                        print(f"    Row {row_idx}: {row}")
        
        # Strategy 3: Analyze text blocks and group by proximity to find containers
        text_dict = page.get_text('dict')
        
        # Look for rectangles/boxes drawn on page
        drawings = page.get_drawings()
        print(f"Found {len(drawings)} drawings/shapes on page {page_idx}")
        
        # Identify box structures
        for drawing in drawings[:10]:  # Sample first 10
            if drawing['type'] == 'l':  # Line
                continue
            # Look for rectangles that might be containers
            rect = drawing.get('rect')
            if rect:
                r = fitz.Rect(rect)
                if r.width > 20 and r.height > 10:  # Minimum size for text container
                    print(f"  Potential box: {r.width:.0f}x{r.height:.0f} at ({r.x0:.0f},{r.y0:.0f})")
                    
                    # Find text inside this box
                    text_inside = []
                    for block in text_dict['blocks']:
                        if block.get('type') == 0:
                            block_rect = fitz.Rect(block['bbox'])
                            if r.contains(block_rect) or r.intersects(block_rect):
                                for line in block.get('lines', []):
                                    for span in line.get('spans', []):
                                        text_inside.append(span['text'])
                    
                    if text_inside:
                        print(f"    Text inside: {' '.join(text_inside)[:50]}")
    
    doc.close()
    return boxes


def calculate_text_constraints(box_width: float, box_height: float, font_size: float) -> Dict:
    """
    Calculate how much text can fit in a box
    
    Returns dict with:
    - max_chars: Maximum characters per line
    - max_lines: Maximum lines that fit
    - max_total_chars: Total characters that can fit
    """
    # Average character width in Helvetica (proportional to font size)
    avg_char_width = font_size * 0.53
    line_height = font_size * 1.2  # Typical line height
    
    # Calculate constraints
    chars_per_line = int(box_width / avg_char_width)
    max_lines = int(box_height / line_height)
    max_total_chars = chars_per_line * max_lines
    
    return {
        'max_chars_per_line': chars_per_line,
        'max_lines': max_lines,
        'max_total_chars': max_total_chars,
        'recommended_font_size': font_size
    }


if __name__ == "__main__":
    print("=== DOCUMENT STRUCTURE ANALYSIS ===\n")
    print("Analyzing: test_dnd_sheet.pdf\n")
    
    boxes = analyze_document_structure('test_dnd_sheet.pdf')
    
    print(f"\n\nTotal boxes identified: {len(boxes)}")
