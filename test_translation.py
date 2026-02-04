"""
End-to-End Translation Test
"""
import sys
import os
sys.path.insert(0, os.path.abspath('.'))

import asyncio
from pathlib import Path
import httpx

print("\n" + "="*70)
print("🧪 MASTRANSLATOR - END-TO-END TEST")
print("="*70)

async def test_translation():
    base_url = "http://localhost:8000"
    
    # Test 1: Health Check
    print("\n1️⃣ Testing Health Endpoint...")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{base_url}/health", timeout=10)
            print(f"   ✅ Health: {response.json()}")
        except Exception as e:
            print(f"   ❌ Health check failed: {e}")
            return False
    
    # Test 2: Languages
    print("\n2️⃣ Testing Languages Endpoint...")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{base_url}/api/languages", timeout=10)
            langs = response.json()
            print(f"   ✅ Languages: {len(langs['languages'])} available")
        except Exception as e:
            print(f"   ❌ Languages check failed: {e}")
            return False
    
    # Test 3: Create a simple test PDF
    print("\n3️⃣ Creating Test PDF...")
    try:
        import fitz  # PyMuPDF
        
        doc = fitz.open()
        page = doc.new_page(width=595, height=842)  # A4 size
        
        # Add some text
        text = """Hello World
        
This is a test document for translation.
It contains multiple lines of text.
The system should translate this to Spanish.

MasTranslator is working!"""
        
        page.insert_text(
            (50, 50),
            text,
            fontsize=12,
            fontname="helv"
        )
        
        test_file = "./test_document.pdf"
        doc.save(test_file)
        doc.close()
        print(f"   ✅ Test PDF created: {test_file}")
        
    except Exception as e:
        print(f"   ❌ PDF creation failed: {e}")
        return False
    
    # Test 4: Upload and Translate
    print("\n4️⃣ Testing Translation (English → Spanish)...")
    print("   📤 Uploading document...")
    
    async with httpx.AsyncClient(timeout=120.0) as client:
        try:
            with open(test_file, "rb") as f:
                files = {"file": ("test.pdf", f, "application/pdf")}
                data = {
                    "source_lang": "en",
                    "target_lang": "es",
                    "preserve_formatting": "true",
                    "enable_ocr": "true"
                }
                
                response = await client.post(
                    f"{base_url}/api/translate",
                    files=files,
                    data=data
                )
                
                if response.status_code == 200:
                    result = response.json()
                    job_id = result.get("job_id")
                    print(f"   ✅ Upload successful! Job ID: {job_id}")
                    
                    # Test 5: Check Status
                    print("\n5️⃣ Monitoring Translation Progress...")
                    max_attempts = 60  # 2 minutes max
                    for attempt in range(max_attempts):
                        await asyncio.sleep(2)
                        
                        status_response = await client.get(
                            f"{base_url}/api/status/{job_id}"
                        )
                        
                        if status_response.status_code == 200:
                            status_data = status_response.json()
                            status = status_data.get("status")
                            progress = status_data.get("progress", 0)
                            
                            print(f"   📊 Progress: {progress}% - Status: {status}")
                            
                            if status == "completed":
                                print(f"\n   ✅ Translation completed!")
                                
                                output_url = status_data.get("output_url")
                                if output_url:
                                    print(f"   📄 Output URL: {output_url}")
                                    
                                    # Test 6: Download
                                    print("\n6️⃣ Testing Download...")
                                    download_url = f"{base_url}{output_url}"
                                    download_response = await client.get(download_url)
                                    
                                    if download_response.status_code == 200:
                                        output_path = "./test_translated.pdf"
                                        with open(output_path, "wb") as f:
                                            f.write(download_response.content)
                                        print(f"   ✅ Downloaded: {output_path}")
                                        print(f"   📦 Size: {len(download_response.content)} bytes")
                                        return True
                                    else:
                                        print(f"   ❌ Download failed: {download_response.status_code}")
                                        return False
                                else:
                                    print(f"   ⚠️ No output_url in response, but translation completed!")
                                    # Check if file exists in outputs folder
                                    import glob
                                    output_files = glob.glob(f"./outputs/{job_id}*")
                                    if output_files:
                                        print(f"   ✅ Output file found: {output_files[0]}")
                                        return True
                                    return False
                                    
                            elif status == "failed":
                                error = status_data.get("error", "Unknown error")
                                print(f"\n   ❌ Translation failed: {error}")
                                return False
                        
                        else:
                            print(f"   ⚠️ Status check failed: {status_response.status_code}")
                    
                    print(f"\n   ⏱️ Timeout waiting for translation")
                    return False
                    
                else:
                    print(f"   ❌ Upload failed: {response.status_code}")
                    print(f"   Response: {response.text}")
                    return False
                    
        except Exception as e:
            print(f"   ❌ Translation test failed: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    return False

# Run the test
if __name__ == "__main__":
    print("\n⏳ Starting comprehensive test...")
    print("   This will take 30-60 seconds...\n")
    
    result = asyncio.run(test_translation())
    
    print("\n" + "="*70)
    if result:
        print("✅ ALL TESTS PASSED!")
        print("="*70)
        print("\n🎉 MasTranslator is fully operational!")
        print("\nYou can now:")
        print("  • Open http://localhost:8000/docs for API testing")
        print("  • Upload your own PDFs for translation")
        print("  • Check ./test_translated.pdf to see the result")
    else:
        print("❌ SOME TESTS FAILED")
        print("="*70)
        print("\n🔍 Check the output above for details")
    print()
