"""Quick test of improved translation"""
import asyncio
import httpx

async def quick_test():
    print("Testing improved D&D sheet translation...")
    
    async with httpx.AsyncClient(timeout=180.0) as client:
        # Upload
        with open("test_dnd_sheet.pdf", "rb") as f:
            response = await client.post(
                "http://localhost:8000/api/translate",
                files={"file": f},
                data={
                    "source_lang": "en",
                    "target_lang": "es",
                    "preserve_formatting": "true",
                    "enable_ocr": "false"
                }
            )
        
        if response.status_code == 200:
            job_id = response.json()["job_id"]
            print(f"Job started: {job_id}")
            
            # Poll
            while True:
                await asyncio.sleep(3)
                status_resp = await client.get(f"http://localhost:8000/api/status/{job_id}")
                status = status_resp.json()
                
                print(f"{status['progress']}% - {status['message']}")
                
                if status['status'] == 'completed':
                    # Download
                    output = await client.get(f"http://localhost:8000{status['output_url']}")
                    with open("dnd_improved.pdf", "wb") as f:
                        f.write(output.content)
                    print(f"\nDone! Saved to dnd_improved.pdf")
                    break
                elif status['status'] == 'failed':
                    print(f"Failed: {status['error']}")
                    break

asyncio.run(quick_test())
