"""
Complete test of new container-aware translation workflow
"""
import sys
sys.path.append('.')

import asyncio
from backend.services.pdf_processor_v2 import PDFProcessorV2
from backend.services.llm_service import LLMService
from backend.utils.logger import logger

# Configuration
PDF_PATH = "test_dnd_sheet.pdf"
OUTPUT_PATH = "dnd_container_aware.pdf"
TARGET_LANGUAGE = "Spanish"
SOURCE_LANGUAGE = "English"
PAGE_NUM = 0  # Test with page 0 first

print("="*70)
print("CONTAINER-AWARE TRANSLATION TEST")
print("="*70)

# Initialize services
print("\n1. Initializing services...")
processor = PDFProcessorV2()
llm_service = LLMService()

# Step 1: Extract containers
print(f"\n2. Extracting text containers from page {PAGE_NUM}...")
text_blocks = processor.extract_text_blocks_container_aware(PDF_PATH, page_num=PAGE_NUM)
print(f"   Found {len(text_blocks)} containers")
print(f"   Total characters: {sum(len(b.text) for b in text_blocks)}")

# Show a few examples
print("\n   Sample containers:")
for i, block in enumerate(text_blocks[:3]):
    print(f"   [{i}] {block.width:.1f}x{block.height:.1f}px - {block.text[:40]}...")

# Step 2: Translate with constraints
print(f"\n3. Translating to {TARGET_LANGUAGE} with container awareness...")
translations = []
fit_failures = 0

async def translate_all():
    global fit_failures
    for i, block in enumerate(text_blocks):
        # Calculate container constraints
        avg_char_width = block.font_size * 0.53
        max_chars_per_line = int(block.width / avg_char_width) if avg_char_width > 0 else 10
        
        line_height = block.font_size * 1.2
        max_lines = int(block.height / line_height) if line_height > 0 else 1
        
        total_available_chars = max_chars_per_line * max_lines
        
        # Translate
        logger.info(f"Translating block {i+1}/{len(text_blocks)}")
        translated = await llm_service.translate_text(
            block.text,
            source_lang=SOURCE_LANGUAGE,
            target_lang=TARGET_LANGUAGE
        )
        
        # Check if it fits
        if len(translated) > total_available_chars:
            logger.info(
                f"Translation too long ({len(translated)} > {total_available_chars})"
            )
            fit_failures += 1
            print(f"   [X] Block {i}: Does not fit ({len(translated)} > {total_available_chars})")
        else:
            print(f"   [OK] Block {i}: Fits ({len(translated)} <= {total_available_chars})")
        
        translations.append((block, translated))

asyncio.run(translate_all())

# Step 3: Create output PDF
print(f"\n4. Creating translated PDF...")
print(f"   Fit failures: {fit_failures}/{len(text_blocks)}")

processor.create_overlay_pdf_container_aware(
    PDF_PATH,
    translations,
    OUTPUT_PATH
)

print(f"\n5. Done! Output saved to: {OUTPUT_PATH}")
print("\n" + "="*70)
print("RESULTS")
print("="*70)
print(f"Containers processed: {len(translations)}")
print(f"Fit naturally: {len(translations) - fit_failures}")
print(f"Required shortening: {fit_failures}")
print(f"Success rate: {(len(translations) - fit_failures) / len(translations) * 100:.1f}%")
print("\nOpen the PDF to see the results!")
