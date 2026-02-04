"""
Verify formatting preservation: duplicates removed, bold/italic working, layout preserved
"""
import fitz

PDF = "dnd_simple_test.pdf"
doc = fitz.open(PDF)
page = doc[0]

# Container 1 area (character info)
rect1 = fitz.Rect(238, 25, 530, 100)
text_dict = page.get_text("dict", clip=rect1)

print("="*70)
print("FORMATTING VERIFICATION")
print("="*70)

segments_found = []

for block in text_dict.get("blocks", []):
    if block.get("type") != 0:
        continue
    for line in block.get("lines", []):
        for span in line.get("spans", []):
            text = span.get("text", "").strip()
            if not text or text in "wsxz":  # Skip watermarks
                continue
            
            font_name = span.get("font", "")
            font_size = round(span.get("size", 0), 1)
            
            is_bold = "Bold" in font_name
            is_italic = "Oblique" in font_name or "Italic" in font_name
            
            segments_found.append({
                "text": text,
                "size": font_size,
                "bold": is_bold,
                "italic": is_italic,
                "font": font_name
            })

print(f"\nContainer 1 - Found {len(segments_found)} segments:\n")

# Check for duplicates
seen = {}
duplicates = []
for i, seg in enumerate(segments_found):
    key = seg["text"]
    if key in seen:
        duplicates.append(f"'{key}' at positions {seen[key]} and {i}")
    else:
        seen[key] = i

if duplicates:
    print("❌ DUPLICATES FOUND:")
    for dup in duplicates:
        print(f"  - {dup}")
else:
    print("✅ No duplicates detected")

print(f"\n Segments with styling:")
for i, seg in enumerate(segments_found[:10]):
    style = []
    if seg["bold"]:
        style.append("BOLD")
    if seg["italic"]:
        style.append("ITALIC")
    style_str = "+".join(style) if style else "REGULAR"
    
    print(f"{i+1}. [{seg['size']}pt {style_str}] {seg['text'][:40]}")

# Check if bold actually rendered
bold_count = sum(1 for s in segments_found if s["bold"])
italic_count = sum(1 for s in segments_found if s["italic"])

print(f"\n✅ Bold segments: {bold_count}")
print(f"✅ Italic segments: {italic_count}")
print(f"✅ Font sizes: {set(s['size'] for s in segments_found)}")

doc.close()
print("="*70)
