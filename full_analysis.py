import fitz

print("=== COMPREHENSIVE ANALYSIS OF dnd_improved.pdf ===\n")

doc = fitz.open('dnd_improved.pdf')

for page_num in range(len(doc)):
    page = doc[page_num]
    print(f"\n{'='*60}")
    print(f"PAGE {page_num + 1}")
    print(f"{'='*60}")
    
    # Get all text
    full_text = page.get_text()
    print(f"\nTotal text length: {len(full_text)} characters")
    
    if len(full_text) < 100:
        print("⚠️ WARNING: Very little text on this page!")
        print(f"Text content: {full_text[:500]}")
    
    # Get text blocks
    blocks = page.get_text('blocks')
    print(f"Total text blocks: {len(blocks)}")
    
    # Analyze each block
    visible_blocks = 0
    empty_blocks = 0
    tiny_blocks = 0
    
    print("\n--- BLOCK ANALYSIS ---")
    for i, block in enumerate(blocks[:30]):  # First 30 blocks
        x, y = block[0], block[1]
        w, h = block[2] - block[0], block[3] - block[1]
        text = block[4].strip()
        
        if not text:
            empty_blocks += 1
            continue
            
        if h < 7 or w < 10:
            tiny_blocks += 1
            print(f"Block {i}: TINY ({w:.0f}x{h:.0f}px) at ({x:.0f},{y:.0f}) - '{text[:30]}'")
        else:
            visible_blocks += 1
            if i < 15:  # Show first 15 visible blocks
                print(f"Block {i}: {w:.0f}x{h:.0f}px at ({x:.0f},{y:.0f}) - '{text[:50]}'")
    
    print(f"\nSummary: {visible_blocks} visible, {tiny_blocks} tiny, {empty_blocks} empty")
    
    # Get detailed text with formatting
    text_dict = page.get_text('dict')
    print(f"\n--- TEXT FORMATTING ANALYSIS ---")
    
    text_blocks_with_content = [b for b in text_dict['blocks'] if b.get('type') == 0]
    print(f"Text blocks: {len(text_blocks_with_content)}")
    
    for i, block in enumerate(text_blocks_with_content[:10]):
        print(f"\nBlock {i}:")
        for line in block.get('lines', [])[:2]:  # First 2 lines per block
            for span in line.get('spans', [])[:1]:  # First span per line
                print(f"  Text: '{span['text'][:40]}'")
                print(f"  Font: {span.get('font')}, Size: {span.get('size'):.1f}pt")
                print(f"  Bbox: {span['bbox']}")

doc.close()

print("\n\n=== COMPARISON WITH ORIGINAL ===\n")

# Compare with original
original = fitz.open('test_dnd_sheet.pdf')
orig_page = original[0]
orig_text = orig_page.get_text()
orig_blocks = orig_page.get_text('blocks')

print(f"Original text length: {len(orig_text)} characters")
print(f"Original blocks: {len(orig_blocks)}")

trans_doc = fitz.open('dnd_improved.pdf')
trans_page = trans_doc[0]
trans_text = trans_page.get_text()
trans_blocks = trans_page.get_text('blocks')

print(f"\nTranslated text length: {len(trans_text)} characters")
print(f"Translated blocks: {len(trans_blocks)}")

if len(trans_text) < len(orig_text) * 0.5:
    print("\n⚠️ CRITICAL: Translated file has less than 50% of original text!")
    print("This indicates text was removed but not replaced properly.")

original.close()
trans_doc.close()
