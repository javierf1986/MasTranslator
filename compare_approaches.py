"""
Compare old line-level vs new container-aware extraction
"""
import sys
sys.path.append('.')

from backend.services.pdf_processor import PDFProcessor
from backend.services.pdf_processor_v2 import PDFProcessorV2

# Test both approaches
pdf_path = "test_dnd_sheet.pdf"

print("="*60)
print("COMPARISON: Line-Level vs Container-Aware Extraction")
print("="*60)

# Old approach
print("\n1. OLD APPROACH (Line-Level Extraction)")
print("-" * 60)
old_processor = PDFProcessor()
old_blocks = old_processor.extract_text_blocks(pdf_path, page_num=0)
print(f"Total blocks extracted: {len(old_blocks)}")
print(f"Total characters: {sum(len(b.text) for b in old_blocks)}")
print("\nFirst 3 blocks:")
for i, block in enumerate(old_blocks[:3]):
    print(f"  Block {i}: {block.width:.1f}x{block.height:.1f}px")
    print(f"    Text: {block.text[:50]}...")
    print(f"    Font: {block.font_name} {block.font_size}pt")

# New approach
print("\n2. NEW APPROACH (Container-Aware Extraction)")
print("-" * 60)
new_processor = PDFProcessorV2()
new_blocks = new_processor.extract_text_blocks_container_aware(pdf_path, page_num=0)
print(f"Total containers extracted: {len(new_blocks)}")
print(f"Total characters: {sum(len(b.text) for b in new_blocks)}")
print("\nFirst 3 containers:")
for i, block in enumerate(new_blocks[:3]):
    print(f"  Container {i}: {block.width:.1f}x{block.height:.1f}px")
    print(f"    Text: {block.text[:50]}...")
    print(f"    Font: {block.font_name} {block.font_size}pt")

print("\n" + "="*60)
print("SUMMARY")
print("="*60)
print(f"Old: {len(old_blocks)} blocks (line-level)")
print(f"New: {len(new_blocks)} containers (box-aware)")
print(f"Reduction: {len(old_blocks) - len(new_blocks)} blocks ({(1 - len(new_blocks)/len(old_blocks))*100:.1f}%)")
print("\nThe new approach extracts ACTUAL document containers")
print("rather than arbitrary line breaks, respecting the")
print("document's intended structure.")
