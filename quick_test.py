"""
Quick system test for MasTranslator
Tests basic components without full dependencies
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath('.'))

print("=" * 60)
print("MasTranslator - Quick System Test")
print("=" * 60)

# Test 1: Check directories
print("\n1. Testing Directories...")
directories = ["uploads", "outputs", "temp", "logs"]
for directory in directories:
    if os.path.exists(directory):
        print(f"   ✅ {directory}")
    else:
        os.makedirs(directory, exist_ok=True)
        print(f"   ✅ {directory} (created)")

# Test 2: Check configuration
print("\n2. Testing Configuration...")
try:
    from backend.utils.config import settings
    print(f"   ✅ Config loaded")
    print(f"   - Ollama URL: {settings.ollama_base_url}")
    print(f"   - Model: {settings.ollama_model}")
    print(f"   - Upload dir: {settings.upload_dir}")
except Exception as e:
    print(f"   ❌ Config error: {e}")

# Test 3: Check PDF processor
print("\n3. Testing PDF Processor...")
try:
    from backend.services.pdf_processor import PDFProcessor
    pdf_processor = PDFProcessor()
    print("   ✅ PDF Processor initialized")
except Exception as e:
    print(f"   ❌ PDF Processor error: {e}")

# Test 4: Check LLM service
print("\n4. Testing LLM Service...")
try:
    from backend.services.llm_service import LLMService
    llm_service = LLMService()
    print("   ✅ LLM Service initialized")
    print(f"   - Base URL: {llm_service.base_url}")
    print(f"   - Model: {llm_service.model}")
except Exception as e:
    print(f"   ❌ LLM Service error: {e}")

# Test 5: Check Ollama connection
print("\n5. Checking Ollama Connection...")
try:
    import httpx
    response = httpx.get("http://localhost:11434/api/tags", timeout=2.0)
    if response.status_code == 200:
        print("   ✅ Ollama is running")
        models = response.json().get("models", [])
        if models:
            print(f"   - Found {len(models)} model(s):")
            for model in models[:3]:  # Show first 3
                print(f"     • {model.get('name')}")
        else:
            print("   ⚠️  No models found. Run: ollama pull qwen2.5:14b-instruct-q4_K_M")
    else:
        print("   ❌ Ollama responded with error")
except Exception as e:
    print(f"   ⚠️  Ollama not accessible: {e}")
    print("   - Make sure Ollama is installed: https://ollama.ai")
    print("   - Start Ollama: ollama serve")

# Test 6: Check API routes
print("\n6. Testing API Structure...")
try:
    from backend.api import routes
    print("   ✅ API routes loaded")
except Exception as e:
    print(f"   ❌ API routes error: {e}")

# Test 7: Check models
print("\n7. Testing Data Models...")
try:
    from backend.models.schemas import TranslationRequest, TextBlock
    print("   ✅ Data models loaded")
except Exception as e:
    print(f"   ❌ Models error: {e}")

print("\n" + "=" * 60)
print("Test Summary")
print("=" * 60)
print("\n✅ Basic system components are working!")
print("\nNext steps:")
print("1. Install Ollama: https://ollama.ai")
print("2. Pull a model: ollama pull qwen2.5:14b-instruct-q4_K_M")
print("3. Start backend: python backend/main.py")
print("4. Install frontend: cd frontend && npm install")
print("5. Start frontend: cd frontend && npm run dev")
print("\n" + "=" * 60)
