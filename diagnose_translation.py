import fitz

# Compare original and translated
original = fitz.open('test_dnd_sheet.pdf')
translated = fitz.open('dnd_improved.pdf')

print("=== ORIGINAL PAGE 0 ===")
orig_page = original[0]
orig_blocks = orig_page.get_text('dict')['blocks']

text_blocks = []
for block in orig_blocks:
    if block.get('type') == 0:  # Text block
        bbox = block['bbox']
        for line in block.get('lines', []):
            for span in line.get('spans', []):
                text = span['text'].strip()
                if text and len(text) > 2:
                    text_blocks.append({
                        'text': text,
                        'bbox': span['bbox'],
                        'size': span['size']
                    })

print(f"Found {len(text_blocks)} text spans in original")
print("\nFirst 20 spans:")
for i, tb in enumerate(text_blocks[:20]):
    x, y = tb['bbox'][0], tb['bbox'][1]
    w, h = tb['bbox'][2] - tb['bbox'][0], tb['bbox'][3] - tb['bbox'][1]
    print(f"{i}: '{tb['text'][:30]}' at ({x:.0f},{y:.0f}) size {w:.0f}x{h:.0f} font={tb['size']:.1f}pt")

print("\n\n=== TRANSLATED PAGE 0 ===")
trans_page = translated[0]
trans_blocks = trans_page.get_text('blocks')

print(f"Found {len(trans_blocks)} blocks in translated")
print("\nFirst 20 blocks:")
for i, b in enumerate(trans_blocks[:20]):
    x, y = b[0], b[1]
    w, h = b[2] - b[0], b[3] - b[1]
    text = b[4].replace('\n', ' ')[:40]
    print(f"{i}: '{text}' at ({x:.0f},{y:.0f}) size {w:.0f}x{h:.0f}")

original.close()
translated.close()
