"""
Diagnostic script to analyze text capture issues
Examines raw character-level data to understand spacing problems
"""
import fitz
from pathlib import Path

def analyze_character_spacing(pdf_path: str, page_num: int = 0):
    """Analyze character-level spacing in PDF"""
    doc = fitz.open(pdf_path)
    page = doc[page_num]
    
    print("="*80)
    print("CHARACTER-LEVEL ANALYSIS")
    print("="*80)
    
    # Get text with detail
    blocks = page.get_text("dict")["blocks"]
    
    for block_idx, block in enumerate(blocks):
        if block.get("type") == 0:  # Text block
            for line_idx, line in enumerate(block.get("lines", [])):
                line_text = "".join([span.get("text", "") for span in line.get("spans", [])])
                
                # Look for problematic text
                if "SKILL" in line_text or "TOUGH" in line_text or "RESI" in line_text:
                    print(f"\n*** Found problematic line in Block {block_idx}, Line {line_idx}")
                    print(f"Full line text: '{line_text}'")
                    print(f"\nSpans in this line:")
                    
                    for span_idx, span in enumerate(line.get("spans", [])):
                        text = span.get("text", "")
                        bbox = span.get("bbox", [0, 0, 0, 0])
                        font_name = span.get("font", "")
                        font_size = span.get("size", 0)
                        
                        print(f"  Span {span_idx}:")
                        print(f"    Text: '{text}'")
                        print(f"    BBox: x0={bbox[0]:.2f}, y0={bbox[1]:.2f}, x1={bbox[2]:.2f}, y1={bbox[3]:.2f}")
                        print(f"    Width: {bbox[2] - bbox[0]:.2f}")
                        print(f"    Font: {font_name}, Size: {font_size}")
                    
                    # Analyze character-level spacing
                    print(f"\n  Character-level analysis:")
                    chars = page.get_text("rawdict")
                    
                    for char_block in chars.get("blocks", []):
                        if char_block.get("type") == 0:
                            for char_line in char_block.get("lines", []):
                                # Check if this is the same line
                                line_bbox = char_line.get("bbox", [0, 0, 0, 0])
                                if abs(line_bbox[1] - line.get("bbox", [0, 0, 0, 0])[1]) < 2:
                                    chars_in_line = []
                                    for char_span in char_line.get("spans", []):
                                        for char_info in char_span.get("chars", []):
                                            char_text = char_info.get("c", "")
                                            char_bbox = char_info.get("bbox", [0, 0, 0, 0])
                                            chars_in_line.append({
                                                "char": char_text,
                                                "x0": char_bbox[0],
                                                "x1": char_bbox[2],
                                                "y0": char_bbox[1],
                                                "width": char_bbox[2] - char_bbox[0]
                                            })
                                    
                                    if chars_in_line:
                                        print(f"\n  Characters (total: {len(chars_in_line)}):")
                                        for i, char in enumerate(chars_in_line):
                                            gap = 0
                                            if i > 0:
                                                gap = char["x0"] - chars_in_line[i-1]["x1"]
                                            
                                            print(f"    [{i:2d}] '{char['char']}' x0={char['x0']:6.2f} x1={char['x1']:6.2f} width={char['width']:5.2f} gap={gap:5.2f}")
                    
                    print("\n" + "-"*80)

def main():
    pdf_path = Path("test_dnd_sheet.pdf")
    
    if not pdf_path.exists():
        print(f"❌ PDF not found: {pdf_path}")
        return
    
    print(f"Analyzing: {pdf_path}")
    analyze_character_spacing(str(pdf_path))

if __name__ == "__main__":
    main()
