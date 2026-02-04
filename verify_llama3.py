"""
Verify llama3:8b improvements with D&D text
Tests the newly selected model
"""
import sys
sys.path.append('.')

import asyncio
from backend.services.llm_service import LLMService
from backend.utils.logger import logger

# D&D texts that were problematic
DND_TEXTS = [
    ("FEATS", "Title"),
    ("SKILLED", "Feat name"),
    ("You gain proficiency in three skills: History, Medicine, and Nature (included in your skills).", "Feat description"),
    ("TOUGH", "Feat name"),
    ("Your maximum Hit Points increase by an amount equal to twice your character level when you gain this feat, then increase by 2 every time you gain a level.", "Feat description"),
]

async def test_llama3():
    """Test llama3:8b with D&D texts"""
    print("="*80)
    print("VERIFYING llama3:8b FOR D&D CHARACTER SHEET TRANSLATION")
    print("="*80)
    print("\nModel: llama3:8b (5.2GB)")
    print("Target: Latin American Spanish")
    print()
    
    llm = LLMService(model="llama3:8b")
    
    for text, context in DND_TEXTS:
        print(f"\n[{context}]")
        print(f"EN: {text}")
        
        translation = await llm.translate_text(text, "English", "Spanish")
        print(f"ES: {translation}")
    
    print("\n" + "="*80)
    print("QUALITY CHECK")
    print("="*80)
    print("""
Expected Quality Markers:
  ✓ "DOTES" or "TALENTOS" for FEATS
  ✓ "HÁBIL" or "COMPETENTE" for SKILLED
  ✓ "competencia" or "dominio" for proficiency
  ✓ "habilidades" (not "destrezas") for skills
  ✓ "RESISTENTE" or "FUERTE" for TOUGH
  ✓ "Puntos de Golpe" or "Puntos de Vida" for Hit Points
  ✓ Natural Latin American phrasing
  ✓ Clean output (no explanations)
    """)

if __name__ == "__main__":
    asyncio.run(test_llama3())
