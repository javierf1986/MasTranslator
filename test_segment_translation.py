"""
Test segment translation in isolation
"""
import sys
sys.path.append('.')

import asyncio
from backend.services.segment_translator import SegmentTranslator
from backend.services.llm_service import LLMService
from backend.services.style_handler import StyledSegment

async def test():
    llm = LLMService()
    translator = SegmentTranslator(llm)
    
    # Create test segments (similar to Container 1)
    segments = [
        StyledSegment(
            text="Neutral Good Will Byer",
            font_size=11.0,
            font_name="DeliveryNote-Regular",
            is_bold=False,
            is_italic=False,
            color=(0, 0, 0)
        ),
        StyledSegment(
            text="ALIGNMENT PLAYER NAME",
            font_size=6.0,
            font_name="ArnoPro-Smbd",
            is_bold=True,
            is_italic=False,
            color=(0, 0, 0)
        ),
        StyledSegment(
            text="1",
            font_size=18.0,
            font_name="DeliveryNote-Regular",
            is_bold=False,
            is_italic=False,
            color=(0, 0, 0)
        )
    ]
    
    print("="*70)
    print("TESTING SEGMENT TRANSLATION")
    print("="*70)
    
    print(f"\nInput: {len(segments)} segments")
    for i, seg in enumerate(segments):
        print(f"  {i+1}. [{seg.font_size}pt] {seg.text}")
    
    print("\nTranslating...")
    result = await translator.translate_segments(segments, "English", "Spanish")
    
    print(f"\nOutput: {len(result)} segments")
    for i, trans in enumerate(result):
        print(f"  {i+1}. {trans}")
    
    print("="*70)

asyncio.run(test())
