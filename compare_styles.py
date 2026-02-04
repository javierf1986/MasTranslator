"""
Compare original vs translated styles for rich text containers
"""
import fitz

ORIGINAL = "test_dnd_sheet.pdf"
TRANSLATED = "dnd_simple_test.pdf"

def get_text_with_styles(pdf_path, container_rect):
    """Extract text with styles from specific rectangle"""
    doc = fitz.open(pdf_path)
    page = doc[0]
    
    # Get text dict from the area
    words = page.get_text("dict", clip=container_rect)
    
    styles = []
    for block in words.get("blocks", []):
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                font_name = span.get("font", "")
                font_size = span.get("size", 0)
                text = span.get("text", "")
                
                is_bold = "Bold" in font_name or "hebo" in font_name or "hebi" in font_name
                is_italic = "Italic" in font_name or "heit" in font_name or "hebi" in font_name
                
                styles.append({
                    "text": text,
                    "size": round(font_size, 1),
                    "bold": is_bold,
                    "italic": is_italic
                })
    
    doc.close()
    return styles

# Container 1: Top left (alignment/player/character)
rect1 = fitz.Rect(17.8, 15.8, 308.8, 87.8)

# Container 2: Weapon attacks
rect2 = fitz.Rect(16.9, 343.4, 349.9, 421.4)

# Container 3: Feats
rect3 = fitz.Rect(469.7, 82.4, 638.7, 234.4)

print("="*70)
print("STYLE COMPARISON: Original vs Translated")
print("="*70)

print("\n### CONTAINER 1: Character Info ###")
print("\nOriginal:")
orig1 = get_text_with_styles(ORIGINAL, rect1)
for i, s in enumerate(orig1[:10]):  # First 10 segments
    style = []
    if s["bold"]: style.append("BOLD")
    if s["italic"]: style.append("ITALIC")
    print(f"  [{s['size']}pt {'+'.join(style) or 'REG'}] {s['text'][:30]}")

print("\nTranslated:")
trans1 = get_text_with_styles(TRANSLATED, rect1)
for i, s in enumerate(trans1[:10]):
    style = []
    if s["bold"]: style.append("BOLD")
    if s["italic"]: style.append("ITALIC")
    print(f"  [{s['size']}pt {'+'.join(style) or 'REG'}] {s['text'][:30]}")

print("\n### CONTAINER 2: Weapon Attacks ###")
print("\nOriginal:")
orig2 = get_text_with_styles(ORIGINAL, rect2)
for i, s in enumerate(orig2[:8]):
    style = []
    if s["bold"]: style.append("BOLD")
    if s["italic"]: style.append("ITALIC")
    print(f"  [{s['size']}pt {'+'.join(style) or 'REG'}] {s['text'][:30]}")

print("\nTranslated:")
trans2 = get_text_with_styles(TRANSLATED, rect2)
for i, s in enumerate(trans2[:8]):
    style = []
    if s["bold"]: style.append("BOLD")
    if s["italic"]: style.append("ITALIC")
    print(f"  [{s['size']}pt {'+'.join(style) or 'REG'}] {s['text'][:30]}")

print("\n" + "="*70)
print("Style preservation check:")
print(f"  Container 1: {len(orig1)} orig segments → {len(trans1)} translated")
print(f"  Container 2: {len(orig2)} orig segments → {len(trans2)} translated")
print("="*70)
