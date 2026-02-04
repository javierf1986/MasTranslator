"""
Test script to verify MasTranslator installation and components
"""
import asyncio
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.abspath('.'))

from backend.services.llm_service import LLMService
from backend.services.pdf_processor import PDFProcessor
from backend.utils.config import settings
from backend.utils.logger import logger


async def test_ollama_connection():
    """Test Ollama connection"""
    print("\n1. Testing Ollama Connection...")
    try:
        llm_service = LLMService()
        is_healthy = await llm_service.health_check()
        if is_healthy:
            print("   ✅ Ollama is running and accessible")
            
            # Check if model is loaded
            model_loaded = await llm_service.check_model_loaded()
            if model_loaded:
                print(f"   ✅ Model '{settings.ollama_model}' is loaded")
            else:
                print(f"   ⚠️  Model '{settings.ollama_model}' not found")
                print(f"   Run: ollama pull {settings.ollama_model}")
            
            return True
        else:
            print("   ❌ Ollama connection failed")
            return False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        print("   Make sure Ollama is running: ollama serve")
        return False


async def test_translation():
    """Test basic translation"""
    print("\n2. Testing Translation...")
    try:
        llm_service = LLMService()
        
        test_text = "Hello, how are you?"
        print(f"   Original: {test_text}")
        
        translated = await llm_service.translate_text(
            test_text,
            source_lang="en",
            target_lang="es"
        )
        
        print(f"   Translated: {translated}")
        print("   ✅ Translation working")
        return True
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False


def test_pdf_processor():
    """Test PDF processor"""
    print("\n3. Testing PDF Processor...")
    try:
        pdf_processor = PDFProcessor()
        print("   ✅ PDF Processor initialized")
        return True
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False


def test_directories():
    """Test required directories"""
    print("\n4. Testing Directories...")
    directories = [
        settings.upload_dir,
        settings.output_dir,
        settings.temp_dir,
        "logs"
    ]
    
    all_exist = True
    for directory in directories:
        if os.path.exists(directory):
            print(f"   ✅ {directory}")
        else:
            print(f"   ⚠️  {directory} (creating...)")
            os.makedirs(directory, exist_ok=True)
            all_exist = False
    
    return all_exist


def test_config():
    """Test configuration"""
    print("\n5. Testing Configuration...")
    print(f"   Ollama URL: {settings.ollama_base_url}")
    print(f"   Model: {settings.ollama_model}")
    print(f"   Upload dir: {settings.upload_dir}")
    print(f"   Output dir: {settings.output_dir}")
    print(f"   OCR GPU: {settings.ocr_gpu}")
    print("   ✅ Configuration loaded")
    return True


async def main():
    """Run all tests"""
    print("=" * 60)
    print("MasTranslator - System Test")
    print("=" * 60)
    
    results = []
    
    # Run tests
    results.append(("Directories", test_directories()))
    results.append(("Configuration", test_config()))
    results.append(("PDF Processor", test_pdf_processor()))
    results.append(("Ollama Connection", await test_ollama_connection()))
    results.append(("Translation", await test_translation()))
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary:")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {name}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"Total: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("\n🎉 All tests passed! System is ready.")
        print("\nStart the application:")
        print("  Backend:  python backend/main.py")
        print("  Frontend: cd frontend && npm run dev")
    else:
        print("\n⚠️  Some tests failed. Please fix the issues above.")
    
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
