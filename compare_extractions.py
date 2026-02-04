"""
Check how PyMuPDF is returning spans vs characters
"""
import fitz
from pathlib import Path

def compare_dict_vs_rawdict(pdf_path: str, page_num: int = 0):
    """Compare span-level vs character-level extraction"""
    doc = fitz.open(pdf_path)
    page = doc[page_num]
    
    print("="*80)
    print("SPAN-LEVEL EXTRACTION (get_text('dict'))")
    print("="*80)
    
    blocks = page.get_text("dict")["blocks"]
    for block_idx, block in enumerate(blocks):
        if block.get("type") == 0:
            for line_idx, line in enumerate(block.get("lines", [])):
                line_text = "".join([span.get("text", "") for span in line.get("spans", [])])
                if "SKILL" in line_text or "TOUGH" in line_text:
                    print(f"\nBlock {block_idx}, Line {line_idx}: '{line_text}'")
                    print(f"Number of spans: {len(line.get('spans', []))}")
                    for span_idx, span in enumerate(line.get("spans", [])):
                        print(f"  Span {span_idx}: '{span.get('text', '')}'")

    print("\n" + "="*80)
    print("RAW CHARACTER-LEVEL EXTRACTION (get_text('rawdict'))")
    print("="*80)
    
    raw = page.get_text("rawdict")
    for block_idx, block in enumerate(raw.get("blocks", [])):
        if block.get("type") == 0:
            for line_idx, line in enumerate(block.get("lines", [])):
                # Reconstruct text from characters
                line_chars = []
                for span in line.get("spans", []):
                    for char in span.get("chars", []):
                        line_chars.append(char.get("c", ""))
                line_text = "".join(line_chars)
                
                if "SKILL" in line_text or "TOUGH" in line_text:
                    print(f"\nBlock {block_idx}, Line {line_idx}: '{line_text}'")
                    print(f"Number of spans: {len(line.get('spans', []))}")
                    for span_idx, span in enumerate(line.get("spans", [])):
                        chars_text = "".join([c.get("c", "") for c in span.get("chars", [])])
                        print(f"  Span {span_idx}: '{chars_text}' ({len(span.get('chars', []))} chars)")

def main():
    pdf_path = Path("test_dnd_sheet.pdf")
    if not pdf_path.exists():
        print(f"Error: {pdf_path} not found")
        return
    
    compare_dict_vs_rawdict(str(pdf_path))

if __name__ == "__main__":
    main()
