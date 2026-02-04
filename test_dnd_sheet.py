"""
Test D&D Character Sheet Translation
"""
import sys
import os
sys.path.insert(0, os.path.abspath('.'))

import asyncio
import httpx

async def test_dnd_sheet():
    print("\n" + "="*70)
    print("🎲 TESTING D&D CHARACTER SHEET TRANSLATION")
    print("="*70)
    
    base_url = "http://localhost:8000"
    test_file = "./test_dnd_sheet.pdf"
    
    print(f"\n📄 File: {test_file}")
    print(f"   Size: {os.path.getsize(test_file)} bytes")
    
    # First, let's inspect the PDF structure
    import fitz
    doc = fitz.open(test_file)
    print(f"\n📊 PDF Analysis:")
    print(f"   Pages: {len(doc)}")
    
    for page_num, page in enumerate(doc):
        text_blocks = page.get_text('blocks')
        print(f"\n   Page {page_num + 1}:")
        print(f"   - Text blocks: {len(text_blocks)}")
        print(f"   - Images: {len(page.get_images())}")
        print(f"   - Drawings: {len(page.get_drawings())}")
        
        # Show first few text blocks
        print(f"\n   Sample text blocks:")
        for i, block in enumerate(text_blocks[:10]):
            text = block[4].strip()
            if text:
                print(f"     {i+1}. {text[:60]}")
    
    doc.close()
    
    # Now test translation
    print("\n\n🔄 Starting Translation (English → Spanish)...")
    
    async with httpx.AsyncClient(timeout=180.0) as client:
        try:
            with open(test_file, "rb") as f:
                files = {"file": ("dnd_sheet.pdf", f, "application/pdf")}
                data = {
                    "source_lang": "en",
                    "target_lang": "es",
                    "preserve_formatting": "true",
                    "enable_ocr": "false"  # Character sheet has native text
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
                    
                    # Monitor progress
                    print("\n📊 Translation Progress:")
                    max_attempts = 90  # 3 minutes max
                    for attempt in range(max_attempts):
                        await asyncio.sleep(2)
                        
                        status_response = await client.get(
                            f"{base_url}/api/status/{job_id}"
                        )
                        
                        if status_response.status_code == 200:
                            status_data = status_response.json()
                            status = status_data.get("status")
                            progress = status_data.get("progress", 0)
                            message = status_data.get("message", "")
                            
                            print(f"   {progress}% - {message}")
                            
                            if status == "completed":
                                print(f"\n✅ Translation Completed!")
                                
                                # Download result
                                output_url = status_data.get("output_url")
                                if output_url:
                                    download_response = await client.get(f"{base_url}{output_url}")
                                    
                                    if download_response.status_code == 200:
                                        output_path = "./test_dnd_sheet_translated.pdf"
                                        with open(output_path, "wb") as f:
                                            f.write(download_response.content)
                                        print(f"\n📥 Downloaded: {output_path}")
                                        print(f"   Size: {len(download_response.content)} bytes")
                                        
                                        # Analyze result
                                        print("\n🔍 Analyzing Translated PDF:")
                                        doc = fitz.open(output_path)
                                        for page_num, page in enumerate(doc):
                                            blocks = page.get_text('blocks')
                                            print(f"\n   Page {page_num + 1}: {len(blocks)} text blocks")
                                            
                                            # Show translated samples
                                            spanish_blocks = [b for b in blocks if any(c in b[4] for c in 'áéíóúñ¿¡')]
                                            print(f"   Spanish text blocks found: {len(spanish_blocks)}")
                                            
                                            if spanish_blocks:
                                                print(f"\n   Sample translations:")
                                                for i, block in enumerate(spanish_blocks[:5]):
                                                    print(f"     {i+1}. {block[4].strip()[:70]}")
                                        
                                        doc.close()
                                        return True
                                        
                            elif status == "failed":
                                error = status_data.get("error", "Unknown error")
                                print(f"\n❌ Translation failed: {error}")
                                return False
                        
                    print(f"\n⏱️ Timeout waiting for translation")
                    return False
                    
                else:
                    print(f"   ❌ Upload failed: {response.status_code}")
                    print(f"   Response: {response.text}")
                    return False
                    
        except Exception as e:
            print(f"   ❌ Test failed: {e}")
            import traceback
            traceback.print_exc()
            return False

if __name__ == "__main__":
    result = asyncio.run(test_dnd_sheet())
    
    print("\n" + "="*70)
    if result:
        print("✅ D&D CHARACTER SHEET TRANSLATION SUCCESSFUL!")
        print("\nCheck test_dnd_sheet_translated.pdf to see the result")
    else:
        print("❌ TRANSLATION FAILED - Check logs for details")
    print("="*70 + "\n")
