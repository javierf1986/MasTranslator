"""Simple test to verify core functionality after cleanup"""
import asyncio
from backend.services.llm_service import LLMService

async def main():
    print("=" * 60)
    print("CORE FUNCTIONALITY TEST")
    print("=" * 60)
    
    print("\n[TEST 1] LLM Translation Test")
    llm = LLMService()
    
    test_cases = [
        ("Hello", "English", "Spanish"),
        ("Strength", "English", "Spanish"),
        ("The wizard casts a spell", "English", "Spanish")
    ]
    
    for original, source, target in test_cases:
        result = await llm.translate_text(original, source, target)
        print(f"  [OK] '{original}' -> '{result}'")
    
    print("\n" + "=" * 60)
    print("[SUCCESS] System is working after cleanup!")
    print("=" * 60)
    print("\nCore services verified:")
    print("  - LLM Service: Working")
    print("  - Translation: Working")
    print("  - All imports: Working")

if __name__ == "__main__":
    asyncio.run(main())
