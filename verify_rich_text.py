"""
Verify that rich text styles are preserved in translated PDF
"""
import fitz

PDF_PATH = "dnd_simple_test.pdf"

print("="*70)
print("RICH TEXT VERIFICATION")
print("="*70)

doc = fitz.open(PDF_PATH)
page = doc[0]

# Get text with font details
blocks = page.get_text("dict")["blocks"]

print(f"\nAnalyzing {len(blocks)} text blocks...")

for block_idx, block in enumerate(blocks):
    if block["type"] != 0:  # Skip non-text blocks
        continue
    
    for line in block["lines"]:
        print(f"\n  Line {block_idx}:")
        for span in line["spans"]:
            font_name = span["font"]
            font_size = span["size"]
            text = span["text"]
            
            # Decode style from font name
            is_bold = "Bold" in font_name or "hebo" in font_name or "hebi" in font_name
            is_italic = "Italic" in font_name or "heit" in font_name or "hebi" in font_name
            
            style_desc = []
            if is_bold:
                style_desc.append("BOLD")
            if is_italic:
                style_desc.append("ITALIC")
            
            style_str = "+".join(style_desc) if style_desc else "REGULAR"
            
            print(f"    [{style_str}] {font_size:.1f}pt: {text[:50]}")

doc.close()
print("\n" + "="*70)
print("Verification complete!")
print("="*70)
