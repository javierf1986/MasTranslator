import fitz

# Deep analysis comparing original and translated PDFs
original = fitz.open('documents/TheWanderingHatAdventureGuide.pdf')
translated = fitz.open('documents/TheWanderingHatAdventureGuide.en.es.pdf')

orig_page = original[0]
trans_page = translated[0]

# Extract all text with full details
print("=== DETAILED EXTRACTION - ORIGINAL ===\n")
orig_dict = orig_page.get_text('dict')
print(f"Total blocks: {len(orig_dict['blocks'])}\n")

original_texts = []
for block_idx, block in enumerate(orig_dict['blocks'][:5]):
    if block.get('type') == 0:
        print(f"Block {block_idx}: bbox {block['bbox']}")
        for line_idx, line in enumerate(block.get('lines', [])):
            print(f"  Line {line_idx}: bbox {line['bbox']}")
            for span_idx, span in enumerate(line.get('spans', [])):
                print(f"    Span {span_idx}: '{span['text']}'")
                print(f"      Font: {span['font']}, Size: {span['size']:.2f}pt")
                print(f"      Color: {span['color']}, Flags: {span.get('flags', 0)}")
                print(f"      Bbox: {span['bbox']}")
                original_texts.append(span)

print("\n\n=== DETAILED EXTRACTION - TRANSLATED ===\n")
trans_dict = trans_page.get_text('dict')
print(f"Total blocks: {len(trans_dict['blocks'])}\n")

translated_texts = []
for block_idx, block in enumerate(trans_dict['blocks'][:5]):
    if block.get('type') == 0:
        print(f"Block {block_idx}: bbox {block['bbox']}")
        for line_idx, line in enumerate(block.get('lines', [])):
            print(f"  Line {line_idx}: bbox {line['bbox']}")
            for span_idx, span in enumerate(line.get('spans', [])):
                print(f"    Span {span_idx}: '{span['text']}'")
                print(f"      Font: {span['font']}, Size: {span['size']:.2f}pt")
                print(f"      Color: {span['color']}, Flags: {span.get('flags', 0)}")
                print(f"      Bbox: {span['bbox']}")
                translated_texts.append(span)

# Compare positioning strategy
print("\n\n=== POSITION MATCHING ANALYSIS ===\n")
print(f"Original has {len(original_texts)} spans in first 5 blocks")
print(f"Translated has {len(translated_texts)} spans in first 5 blocks")

if len(original_texts) > 0 and len(translated_texts) > 0:
    print("\nComparing first few spans:")
    for i in range(min(3, len(original_texts), len(translated_texts))):
        o = original_texts[i]
        t = translated_texts[i]
        
        print(f"\n--- Span {i+1} ---")
        print(f"Original: '{o['text']}'")
        print(f"  Position: ({o['bbox'][0]:.1f}, {o['bbox'][1]:.1f})")
        print(f"  Size: {o['size']:.1f}pt, Font: {o['font']}")
        
        print(f"Translated: '{t['text']}'")
        print(f"  Position: ({t['bbox'][0]:.1f}, {t['bbox'][1]:.1f})")
        print(f"  Size: {t['size']:.1f}pt, Font: {t['font']}")
        
        x_diff = t['bbox'][0] - o['bbox'][0]
        y_diff = t['bbox'][1] - o['bbox'][1]
        size_ratio = t['size'] / o['size'] if o['size'] > 0 else 0
        
        print(f"Delta: X={x_diff:.1f}px, Y={y_diff:.1f}px")
        print(f"Font size ratio: {size_ratio:.3f}")

original.close()
translated.close()
