"""
Quick Model Test - Single Text Sample
Tests one phrase with all available models
"""
import sys
sys.path.append('.')

import asyncio
from backend.services.llm_service import LLMService
from backend.utils.logger import logger

# Single test text
TEST_TEXT = "You gain proficiency in three skills: History, Medicine, and Nature."

# Models to test
MODELS = [
    "qwen2.5:7b",
    "mistral:7b-instruct",
    "llama3:8b",
    "gemma2:9b",
]

async def test_single_model(model_name: str):
    """Test a single model"""
    try:
        print(f"\nTesting {model_name}...", flush=True)
        llm = LLMService(model=model_name)
        translation = await llm.translate_text(TEST_TEXT, "English", "Spanish")
        print(f"✓ {model_name}:")
        print(f"  → {translation}")
        return translation
    except Exception as e:
        print(f"✗ {model_name} failed: {e}")
        return None

async def quick_test():
    """Quick test of all models"""
    print("="*70)
    print("QUICK MODEL TEST - LATIN AMERICAN SPANISH")
    print("="*70)
    print(f"\nOriginal text:\n  {TEST_TEXT}")
    print("\nExpected (Latin American Spanish):")
    print("  → Obtienes competencia en tres habilidades: Historia, Medicina y Naturaleza.")
    print("\nTranslations:")
    
    results = {}
    for model in MODELS:
        result = await test_single_model(model)
        results[model] = result
    
    print("\n" + "="*70)
    print("EVALUATION")
    print("="*70)
    print("\nCheck for:")
    print("  ✓ 'habilidades' (not 'destrezas') - Latin American preference")
    print("  ✓ 'competencia' or 'dominio' (for proficiency)")
    print("  ✓ Natural phrasing")
    print("  ✓ Clean output (no explanations)")
    
    return results

if __name__ == "__main__":
    asyncio.run(quick_test())
