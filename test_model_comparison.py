"""
Model Comparison Test for Spanish Translation
Tests different LLM models to find the best for Latin American Spanish
"""
import sys
sys.path.append('.')

import asyncio
from backend.services.llm_service import LLMService
from backend.utils.logger import logger

# Test texts from D&D character sheet (Container 3 - FEATS section)
TEST_TEXTS = {
    "title": "FEATS",
    "feat_name_1": "SKILLED",
    "feat_desc_1": "You gain proficiency in three skills: History, Medicine, and Nature (included in your skills).",
    "feat_name_2": "TOUGH",
    "feat_desc_2": "Your maximum Hit Points increase by an amount equal to twice your character level when you gain this feat, then increase by 2 every time you gain a level.",
    "container_full": """FEATS

SKILLED
You gain proficiency in three skills: History, Medicine, and Nature (included in your skills).

TOUGH
Your maximum Hit Points increase by an amount equal to twice your character level when you gain this feat, then increase by 2 every time you gain a level."""
}

# Models to test (all fit in 6GB VRAM)
MODELS_TO_TEST = [
    "qwen2.5:7b",
    "mistral:7b-instruct",
    "llama3:8b",
    "gemma2:9b",
]

async def test_model(model_name: str, text_key: str, text: str):
    """Test a single model with a text sample"""
    try:
        llm = LLMService(model=model_name)
        translation = await llm.translate_text(text, "English", "Spanish")
        return translation
    except Exception as e:
        logger.error(f"Model {model_name} failed: {e}")
        return f"ERROR: {str(e)}"

async def compare_models():
    """Compare all models on test texts"""
    print("="*80)
    print("MODEL COMPARISON FOR LATIN AMERICAN SPANISH TRANSLATION")
    print("="*80)
    print("\nTesting models:", ", ".join(MODELS_TO_TEST))
    print("\n" + "="*80)
    
    results = {}
    
    # Test each model with key texts
    for text_key in ["feat_name_1", "feat_desc_1", "feat_name_2"]:
        text = TEST_TEXTS[text_key]
        print(f"\n### Test: {text_key} ###")
        print(f"Original: {text[:60]}...")
        print()
        
        results[text_key] = {}
        
        for model in MODELS_TO_TEST:
            print(f"  Testing {model}...", end=" ", flush=True)
            translation = await test_model(model, text_key, text)
            results[text_key][model] = translation
            print(f"✓")
    
    # Display results
    print("\n" + "="*80)
    print("RESULTS")
    print("="*80)
    
    for text_key in ["feat_name_1", "feat_desc_1", "feat_name_2"]:
        print(f"\n### {text_key.upper()} ###")
        print(f"Original: \"{TEST_TEXTS[text_key][:80]}...\"")
        print()
        
        for model in MODELS_TO_TEST:
            translation = results[text_key][model]
            print(f"  [{model}]")
            print(f"  → {translation[:100]}...")
            print()
    
    # Analysis
    print("="*80)
    print("EVALUATION CRITERIA")
    print("="*80)
    print("""
For Latin American Spanish, look for:
  ✓ "habilidad" (not "destreza") for "skill"
  ✓ "competencia"/"dominio" for "proficiency"
  ✓ "puntos de golpe"/"puntos de vida" for "Hit Points"
  ✓ Natural Latin American phrasing
  ✓ Gaming/fantasy terminology familiarity
  ✓ Clean output without explanations
    
Scoring (manual review needed):
  - Terminology accuracy (0-10)
  - Grammar/fluency (0-10)
  - Latin American dialect (0-10)
  - Clean output (0-10)
    """)
    
    return results

if __name__ == "__main__":
    print("NOTE: Make sure all models are pulled in Ollama first:")
    print("  ollama pull qwen2.5:7b")
    print("  ollama pull mistral:7b-instruct")
    print("  ollama pull llama3:8b")
    print("  ollama pull gemma2:9b")
    print()
    input("Press Enter to continue...")
    
    asyncio.run(compare_models())
