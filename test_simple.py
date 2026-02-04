"""
Simple test - just translate 3 containers to verify the approach works
"""
import sys
sys.path.append('.')

import asyncio
from backend.services.pdf_processor_v2 import PDFProcessorV2
from backend.services.llm_service import LLMService
from backend.utils.logger import logger

PDF_PATH = "test_dnd_sheet.pdf"
OUTPUT_PATH = "dnd_simple_test.pdf"
TARGET_LANGUAGE = "Spanish"
SOURCE_LANGUAGE = "English"

print("="*70)
print("SIMPLE CONTAINER-AWARE TRANSLATION TEST (3 containers)")
print("="*70)

# Initialize
processor = PDFProcessorV2()
llm_service = LLMService()

# Extract containers (keep as TextBox with styled_segments)
print("\n1. Extracting containers from page 0...")
text_boxes = processor.find_text_containers(PDF_PATH, page_num=0)

# Filter out junk
valid_boxes = [box for box in text_boxes if len(box.original_text.strip()) >= 2]
print(f"   Found {len(valid_boxes)} containers")

# Test with just first 3 containers
test_boxes = valid_boxes[:3]
print(f"\n2. Testing with first 3 containers:")
for i, box in enumerate(test_boxes):
    print(f"   [{i}] {box.width:.0f}x{box.height:.0f}px - {box.original_text[:40]}...")
    print(f"       Styled segments: {len(box.styled_segments) if box.styled_segments else 0}")

# Translate
print(f"\n3. Translating to {TARGET_LANGUAGE}...")
translations = []

async def translate_test():
    for i, box in enumerate(test_boxes):
        avg_char_width = box.font_size * 0.53
        max_chars = int(box.width / avg_char_width) if avg_char_width > 0 else 10
        line_height = box.font_size * 1.2
        max_lines = int(box.height / line_height) if line_height > 0 else 1
        total_available = max_chars * max_lines
        
        print(f"\n   Container {i+1}:")
        print(f"     Original: {len(box.original_text)} chars")
        print(f"     Capacity: {total_available} chars")
        
        translated = await llm_service.translate_text(
            box.original_text,
            source_lang=SOURCE_LANGUAGE,
            target_lang=TARGET_LANGUAGE
        )
        
        print(f"     Translated: {len(translated)} chars")
        
        if len(translated) <= total_available:
            print(f"     Result: FITS")
        else:
            print(f"     Result: TOO LONG (needs {len(translated) - total_available} fewer chars)")
        
        translations.append((box, translated))  # Pass TextBox, not TextBlock

asyncio.run(translate_test())

# Create PDF
async def create_pdf():
    print(f"\n4. Creating output PDF...")
    await processor.create_overlay_pdf_container_aware(
        PDF_PATH,
        translations,
        OUTPUT_PATH,
        SOURCE_LANGUAGE,
        TARGET_LANGUAGE
    )

asyncio.run(create_pdf())

print(f"\n5. Done! Output: {OUTPUT_PATH}")
print(f"\nTranslated {len(translations)} containers")
print("Open the PDF to verify quality")
