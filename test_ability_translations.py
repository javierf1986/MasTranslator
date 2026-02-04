"""
Test ability score translations directly
"""
import sys
sys.path.append('.')

import asyncio
from backend.services.llm_service import LLMService

async def test_ability_translations():
    llm = LLMService(model="llama3:8b")
    
    print("="*80)
    print("TESTING ABILITY SCORE TRANSLATIONS")
    print("="*80)
    
    # Test each ability score with its full context (as it appears in the PDF)
    test_cases = [
        ("STRENGTH -1 MODIFIER SCORE -1 SAVING THROW -1 ATHLETICS", "FUERZA"),
        ("DEXTERITY +1 MODIFIER SCORE +1 SAVING THROW +1 ACROBATICS +3 SLEIGHT OF HAND +1 STEALTH", "DESTREZA"),
        ("CONSTITUTION +1 MODIFIER SCORE +1 SAVING THROW", "CONSTITUCIÓN"),
        ("INTELLIGENCE +3 MODIFIER SCORE +5 SAVING THROW +5 ARCANA +5 HISTORY +5 INVESTIGATION +5 NATURE +5 RELIGION", "INTELIGENCIA"),
        ("WISDOM +3 MODIFIER SCORE +5 SAVING THROW +3 ANIMAL HANDLING +5 INSIGHT +5 MEDICINE +5 PERCEPTION +5 SURVIVAL", "SABIDURÍA"),
        ("CHARISMA +0 MODIFIER SCORE +0 SAVING THROW +0 DECEPTION +0 INTIMIDATION +0 PERFORMANCE +0 PERSUASION", "CARISMA")
    ]
    
    print("\nTRANSLATIONS:")
    
    for text, expected_first_word in test_cases:
        translation = await llm.translate_text(text, "English", "Spanish")
        first_word = translation.split()[0] if translation else ""
        
        status = "OK" if expected_first_word.upper() in first_word.upper() else "WRONG"
        
        print(f"\nOriginal: {text[:40]}...")
        print(f"Translation: {translation[:60]}...")
        print(f"First word: '{first_word}' (expected: {expected_first_word}) [{status}]")
    
    print("\n" + "="*80)

if __name__ == "__main__":
    asyncio.run(test_ability_translations())
