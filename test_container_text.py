"""
Test the actual container extraction to see where text gets split
"""
import sys
sys.path.append('.')

from backend.services.pdf_processor_v2 import PDFProcessorV2

def test_container_extraction():
    processor = PDFProcessorV2()
    pdf_path = "test_dnd_sheet.pdf"
    
    print("="*80)
    print("CONTAINER-BASED TEXT EXTRACTION")
    print("="*80)
    
    containers = processor.find_text_containers(pdf_path, page_num=0)
    
    print(f"\nFound {len(containers)} containers")
    
    # Look for containers with SKILL or TOUGH
    for i, container in enumerate(containers):
        text = container.original_text
        if "SKILL" in text or "TOUGH" in text:
            print(f"\n{'='*60}")
            print(f"Container {i}: {container.box_id}")
            print(f"Text: '{text[:100]}...' (length: {len(text)})")
            print(f"Position: x={container.x:.1f}, y={container.y:.1f}")
            print(f"Size: w={container.width:.1f} x h={container.height:.1f}")
            
            # Show styled segments if available
            if container.styled_segments:
                print(f"\nStyled Segments ({len(container.styled_segments)}):")
                for j, seg in enumerate(container.styled_segments):
                    print(f"  [{j}] '{seg.text[:50]}...' (size={seg.font_size:.1f}, bold={seg.is_bold})")

if __name__ == "__main__":
    test_container_extraction()
