"""
Inspect the actual translated PDF in detail
"""
import sys
import os
sys.path.insert(0, os.path.abspath('.'))

import fitz

print("\n" + "="*70)
print("🔍 PDF INSPECTION")
print("="*70)

# Check both PDFs
original = fitz.open("test_document.pdf")
translated = fitz.open("test_translated.pdf")

print("\n📄 ORIGINAL PDF:")
print(f"   Pages: {len(original)}")
for i, page in enumerate(original):
    print(f"\n   Page {i+1}:")
    print(f"   - Text blocks: {len(page.get_text('blocks'))}")
    print(f"   - Drawings: {len(page.get_drawings())}")
    text = page.get_text()
    print(f"   - Content:\n{text[:200]}")

print("\n\n📄 TRANSLATED PDF:")
print(f"   Pages: {len(translated)}")
for i, page in enumerate(translated):
    print(f"\n   Page {i+1}:")
    blocks = page.get_text('blocks')
    print(f"   - Text blocks: {len(blocks)}")
    print(f"   - Drawings: {len(page.get_drawings())}")
    
    print(f"\n   - All text blocks:")
    for j, block in enumerate(blocks):
        print(f"     Block {j}: {block[4][:100]}")
    
    print(f"\n   - Full extracted text:")
    text = page.get_text()
    print(f"{text}")

original.close()
translated.close()

print("\n" + "="*70)
print("🔍 CHECKING LATEST TRANSLATION OUTPUT")
print("="*70)

# Check the actual output from the server
import glob
outputs = sorted(glob.glob("./outputs/*_translated.pdf"), key=os.path.getmtime, reverse=True)
if outputs:
    latest = outputs[0]
    print(f"\n📄 Latest server output: {latest}")
    doc = fitz.open(latest)
    print(f"   Pages: {len(doc)}")
    
    for i, page in enumerate(doc):
        print(f"\n   Page {i+1}:")
        blocks = page.get_text('blocks')
        print(f"   - Text blocks: {len(blocks)}")
        
        for j, block in enumerate(blocks):
            print(f"     Block {j}: {block[4][:150]}")
    
    doc.close()
