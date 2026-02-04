"""
Proper end-to-end test with the actual D&D character sheet
"""
import asyncio
import sys
from pathlib import Path

# Fix Windows encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

from backend.services.pdf_processor_v2 import PDFProcessorV2, build_container_hierarchy, refine_container_text_hierarchy
from backend.services.llm_service import LLMService
from backend.services.segment_translator import SegmentTranslator

async def test_full_translation():
    print("=" * 70)
    print("FULL SYSTEM TEST - D&D Character Sheet Translation")
    print("=" * 70)
    
    # Input/output paths
    input_pdf = Path("documents/test_dnd_sheet.pdf")
    output_pdf = Path("outputs/test_translation_output.pdf")
    
    if not input_pdf.exists():
        print(f"\n[ERROR] Input PDF not found: {input_pdf}")
        print("Available PDFs in documents/:")
        for pdf in Path("documents").glob("*.pdf"):
            print(f"  - {pdf.name}")
        return False
    
    print(f"\n[1/5] Input: {input_pdf}")
    print(f"[1/5] Output: {output_pdf}")
    print(f"[1/5] PDF size: {input_pdf.stat().st_size / 1024:.1f} KB")
    
    # Initialize services
    print("\n[2/5] Initializing services...")
    processor = PDFProcessorV2()
    llm_service = LLMService()
    print("  [OK] Services initialized")
    
    # Extract containers
    print("\n[3/5] Extracting text containers...")
    try:
        containers = processor.find_text_containers(str(input_pdf), page_num=0)
        print(f"  [OK] Found {len(containers)} text containers")
        
        if len(containers) == 0:
            print("  [ERROR] No containers found!")
            return False
        
    except Exception as e:
        print(f"  [ERROR] Container extraction failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Translate
    print("\n[4/5] Translating containers...")
    try:
        translations = []
        
        for i, container in enumerate(containers, 1):
            if i <= 3 or i % 5 == 0:  # Show progress for first 3 and every 5th
                preview = container.original_text[:50].replace('\n', ' ')
                print(f"  Translating {i}/{len(containers)}: '{preview}...'")
            
            translated_text = await llm_service.translate_text(
                container.original_text,
                "English",
                "Spanish"
            )
            translations.append((container, translated_text))
        
        print(f"  [OK] Translated all {len(translations)} containers")
        
    except Exception as e:
        print(f"  [ERROR] Translation failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Create output PDF
    print("\n[5/5] Creating translated PDF...")
    try:
        result = await processor.create_overlay_pdf_container_aware(
            str(input_pdf),
            translations,
            str(output_pdf),
            "English",
            "Spanish"
        )
        
        if Path(result).exists():
            size_kb = Path(result).stat().st_size / 1024
            print(f"  [OK] PDF created: {result}")
            print(f"  [OK] Output size: {size_kb:.1f} KB")
        else:
            print(f"  [ERROR] Output file not created: {result}")
            return False
            
    except Exception as e:
        print(f"  [ERROR] PDF creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Verify output
    print("\n" + "=" * 70)
    print("[SUCCESS] Full translation pipeline completed!")
    print("=" * 70)
    print(f"\nInput:  {input_pdf}")
    print(f"Output: {output_pdf}")
    print("\nYou can now review the translated PDF.")
    
    return True

if __name__ == "__main__":
    success = asyncio.run(test_full_translation())
    sys.exit(0 if success else 1)
