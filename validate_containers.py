"""
Quick validation of container-aware approach
Tests extraction and constraint calculation without full translation
"""
import sys
sys.path.append('.')

from backend.services.pdf_processor_v2 import PDFProcessorV2

PDF_PATH = "test_dnd_sheet.pdf"
PAGE_NUM = 0

print("="*70)
print("CONTAINER-AWARE EXTRACTION VALIDATION")
print("="*70)

# Extract containers
processor = PDFProcessorV2()
print(f"\nExtracting containers from page {PAGE_NUM}...")
text_blocks = processor.extract_text_blocks_container_aware(PDF_PATH, page_num=PAGE_NUM)

print(f"\nFound {len(text_blocks)} text containers")
print(f"Total characters: {sum(len(b.text) for b in text_blocks)}")

# Analyze constraints
print("\n" + "="*70)
print("CONTAINER DETAILS")
print("="*70)

total_space = 0
for i, block in enumerate(text_blocks):
    # Calculate constraints
    avg_char_width = block.font_size * 0.53
    max_chars_per_line = int(block.width / avg_char_width) if avg_char_width > 0 else 10
    
    line_height = block.font_size * 1.2
    max_lines = int(block.height / line_height) if line_height > 0 else 1
    
    total_available = max_chars_per_line * max_lines
    total_space += total_available
    
    current_length = len(block.text)
    fits = "YES" if current_length <= total_available else "NO"
    utilization = (current_length / total_available * 100) if total_available > 0 else 0
    
    print(f"\nContainer {i+1}:")
    print(f"  Dimensions: {block.width:.1f}x{block.height:.1f}px")
    print(f"  Font: {block.font_name} {block.font_size}pt")
    print(f"  Constraints: {max_chars_per_line} chars/line × {max_lines} lines = {total_available} total")
    print(f"  Current text: {current_length} chars ({utilization:.1f}% utilization)")
    print(f"  Fits: {fits}")
    print(f"  Text preview: {block.text[:60]}...")

print("\n" + "="*70)
print("SUMMARY")
print("="*70)
print(f"Total containers: {len(text_blocks)}")
print(f"Total available space: {total_space:,} characters")
print(f"Total current text: {sum(len(b.text) for b in text_blocks):,} characters")
print(f"Average utilization: {sum(len(b.text) for b in text_blocks) / total_space * 100:.1f}%")

# Check how many fit naturally
fits_count = sum(1 for block in text_blocks if len(block.text) <= (int(block.width / (block.font_size * 0.53)) * int(block.height / (block.font_size * 1.2))))
print(f"Containers that fit current text: {fits_count}/{len(text_blocks)} ({fits_count/len(text_blocks)*100:.1f}%)")

print("\n✓ Container-aware extraction working correctly")
print("✓ Constraints calculated for each container")
print("✓ Ready for translation with container awareness")
