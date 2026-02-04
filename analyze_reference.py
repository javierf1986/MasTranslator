import fitz

# Open original and translated reference files
original = fitz.open('documents/TheWanderingHatAdventureGuide.pdf')
translated = fitz.open('documents/TheWanderingHatAdventureGuide.en.es.pdf')

print("=== ANALYZING REFERENCE TRANSLATION BEHAVIOR ===\n")

# Compare first page
orig_page = original[0]
trans_page = translated[0]

print(f"Original pages: {len(original)}")
print(f"Translated pages: {len(translated)}")

# Get text blocks from both
orig_blocks = orig_page.get_text('dict')['blocks']
trans_blocks = trans_page.get_text('dict')['blocks']

print(f"\nOriginal blocks: {len([b for b in orig_blocks if b.get('type') == 0])}")
print(f"Translated blocks: {len([b for b in trans_blocks if b.get('type') == 0])}")

# Analyze a few text blocks in detail
print("\n=== ORIGINAL TEXT BLOCKS (first 10) ===")
orig_texts = []
for i, block in enumerate(orig_blocks[:15]):
    if block.get('type') == 0:
        bbox = block['bbox']
        for line in block.get('lines', [])[:1]:  # First line only
            for span in line.get('spans', [])[:1]:  # First span only
                text = span['text'].strip()
                if text:
                    orig_texts.append({
                        'text': text,
                        'bbox': bbox,
                        'font': span.get('font'),
                        'size': span.get('size'),
                        'color': span.get('color')
                    })
                    print(f"{len(orig_texts)}. '{text[:40]}'")
                    print(f"   Pos: ({bbox[0]:.1f}, {bbox[1]:.1f}) Size: {bbox[2]-bbox[0]:.1f}x{bbox[3]-bbox[1]:.1f}")
                    print(f"   Font: {span.get('font')} {span.get('size'):.1f}pt Color: {span.get('color')}")
                    if len(orig_texts) >= 10:
                        break
            if len(orig_texts) >= 10:
                break
    if len(orig_texts) >= 10:
        break

print("\n=== TRANSLATED TEXT BLOCKS (first 10) ===")
trans_texts = []
for i, block in enumerate(trans_blocks[:15]):
    if block.get('type') == 0:
        bbox = block['bbox']
        for line in block.get('lines', [])[:1]:
            for span in line.get('spans', [])[:1]:
                text = span['text'].strip()
                if text:
                    trans_texts.append({
                        'text': text,
                        'bbox': bbox,
                        'font': span.get('font'),
                        'size': span.get('size'),
                        'color': span.get('color')
                    })
                    print(f"{len(trans_texts)}. '{text[:40]}'")
                    print(f"   Pos: ({bbox[0]:.1f}, {bbox[1]:.1f}) Size: {bbox[2]-bbox[0]:.1f}x{bbox[3]-bbox[1]:.1f}")
                    print(f"   Font: {span.get('font')} {span.get('size'):.1f}pt Color: {span.get('color')}")
                    if len(trans_texts) >= 10:
                        break
            if len(trans_texts) >= 10:
                break
    if len(trans_texts) >= 10:
        break

# Check for position matching
print("\n=== POSITION COMPARISON ===")
for i in range(min(5, len(orig_texts), len(trans_texts))):
    orig = orig_texts[i]
    trans = trans_texts[i]
    
    x_diff = abs(orig['bbox'][0] - trans['bbox'][0])
    y_diff = abs(orig['bbox'][1] - trans['bbox'][1])
    size_diff = abs(orig['size'] - trans['size']) if orig['size'] and trans['size'] else 0
    
    print(f"\nPair {i+1}:")
    print(f"  Original: '{orig['text'][:30]}'")
    print(f"  Translated: '{trans['text'][:30]}'")
    print(f"  Position delta: X={x_diff:.1f}px, Y={y_diff:.1f}px")
    print(f"  Size delta: {size_diff:.1f}pt (orig={orig['size']:.1f}, trans={trans['size']:.1f})")

# Check if overlays are used
print("\n=== CHECKING FOR OVERLAY TECHNIQUE ===")
# Look for rectangles or annotations
annots = trans_page.annots()
if annots:
    print(f"Found {len(list(annots))} annotations in translated page")

# Render small area to check for background rectangles
print("\nRendering sample areas to check background...")
test_bbox = fitz.Rect(100, 100, 200, 150)
orig_pix = orig_page.get_pixmap(clip=test_bbox)
trans_pix = trans_page.get_pixmap(clip=test_bbox)

# Sample center pixel colors
orig_sample = orig_pix.pixel(50, 25)
trans_sample = trans_pix.pixel(50, 25)
print(f"Original pixel (100,100): {orig_sample}")
print(f"Translated pixel (100,100): {trans_sample}")

original.close()
translated.close()

print("\n=== ANALYSIS COMPLETE ===")
