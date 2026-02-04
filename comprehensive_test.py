"""
Comprehensive formatting test - check all improvements
"""
import fitz

PDF = "dnd_simple_test.pdf"
doc = fitz.open(PDF)
page = doc[0]

print("="*70)
print("COMPREHENSIVE FORMATTING VERIFICATION")
print("="*70)

# Test Container 2 (Weapon Attacks) for better styling test
rect2 = fitz.Rect(236, 189, 570, 268)
text_dict = page.get_text("dict", clip=rect2)

segments = []
for block in text_dict.get("blocks", []):
    if block.get("type") != 0:
        continue
    for line in block.get("lines", []):
        for span in line.get("spans", []):
            text = span.get("text", "").strip()
            if not text or text in "wsxz":
                continue
            
            font = span.get("font", "")
            size = round(span.get("size", 0), 1)
            is_bold = "Bold" in font
            is_italic = "Oblique" in font or "Italic" in font
            
            segments.append({
                "text": text,
                "size": size,
                "bold": is_bold,
                "italic": is_italic
            })

print(f"\n### Container 2 (Weapon Attacks) - {len(segments)} segments ###\n")

# Check duplicates
seen_texts = {}
for i, seg in enumerate(segments):
    text = seg["text"]
    if text in seen_texts:
        print(f"❌ DUPLICATE: '{text}' at positions {seen_texts[text]} and {i}")
    else:
        seen_texts[text] = i

if len(seen_texts) == len(segments):
    print("✅ No duplicates found")

# Show styling
print(f"\nSegments:")
for i, seg in enumerate(segments[:10]):
    style_parts = []
    if seg["bold"]:
        style_parts.append("BOLD")
    if seg["italic"]:
        style_parts.append("ITALIC")
    style_str = "+".join(style_parts) if style_parts else "REGULAR"
    
    print(f"{i+1}. [{seg['size']:4.1f}pt {style_str:8}] {seg['text'][:45]}")

# Statistics
bold_count = sum(1 for s in segments if s["bold"])
sizes = set(s["size"] for s in segments)

print(f"\n### Statistics ###")
print(f"✅ Total segments: {len(segments)}")
print(f"✅ Bold segments: {bold_count}/{len(segments)}")
print(f"✅ Italic segments: {sum(1 for s in segments if s['italic'])}/{len(segments)}")
print(f"✅ Unique font sizes: {sorted(sizes)}")
print(f"✅ Unique texts: {len(seen_texts)}")

doc.close()
print("="*70)
