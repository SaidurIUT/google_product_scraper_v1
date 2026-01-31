# test_ollama.py

import aiohttp
import asyncio
import json
import os

async def test_ollama_connection():
    """Test if Ollama is running and accessible."""
    llm_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    model = os.getenv("OLLAMA_MODEL", "llama3").replace("ollama/", "")
    
    print(f"🧪 Testing Ollama Connection")
    print(f"   URL: {llm_url}")
    print(f"   Model: {model}\n")
    
    async with aiohttp.ClientSession() as session:
        # Test 1: Check if Ollama is running
        print("Test 1: Checking if Ollama server is running...")
        try:
            async with session.get(f"{llm_url}/api/tags", timeout=aiohttp.ClientTimeout(total=5)) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    models = [m['name'] for m in data.get('models', [])]
                    print(f"   ✅ Ollama is running!")
                    print(f"   📦 Available models: {models}\n")
                else:
                    print(f"   ❌ Ollama returned status {resp.status}\n")
                    return False
        except Exception as e:
            print(f"   ❌ Cannot connect to Ollama: {e}")
            print(f"   💡 Make sure Ollama is running with: ollama serve\n")
            return False
        
        # Test 2: Check if the specified model exists
        print(f"Test 2: Checking if model '{model}' is available...")
        if model in models:
            print(f"   ✅ Model '{model}' is available!\n")
        else:
            print(f"   ⚠️  Model '{model}' not found!")
            print(f"   💡 Pull the model with: ollama pull {model}\n")
            return False
        
        # Test 3: Simple generation test
        print("Test 3: Testing simple generation...")
        test_prompt = "Return only this JSON: {\"test\": \"success\", \"number\": 42}"
        
        try:
            async with session.post(
                f"{llm_url}/api/generate",
                json={
                    "model": model,
                    "prompt": test_prompt,
                    "stream": False,
                    "format": "json"
                },
                timeout=aiohttp.ClientTimeout(total=30)
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    response = data.get('response', '')
                    print(f"   ✅ Generation successful!")
                    print(f"   📝 Response: {response[:200]}\n")
                    
                    # Try to parse as JSON
                    try:
                        parsed = json.loads(response)
                        print(f"   ✅ Response is valid JSON!")
                        print(f"   📊 Parsed: {parsed}\n")
                    except json.JSONDecodeError:
                        print(f"   ⚠️  Response is not valid JSON")
                        print(f"   This might cause issues with product extraction\n")
                else:
                    print(f"   ❌ Generation failed with status {resp.status}\n")
                    return False
        except asyncio.TimeoutError:
            print(f"   ❌ Generation timed out (30s)")
            print(f"   💡 Your model might be too slow or needs more resources\n")
            return False
        except Exception as e:
            print(f"   ❌ Generation error: {e}\n")
            return False
        
        # Test 4: Product extraction simulation
        print("Test 4: Testing product extraction with sample HTML...")
        sample_html = """
        <div class="product">
            <h1>Sundarban Honey 500gm</h1>
            <span class="price">৳850</span>
            <img src="https://example.com/honey.jpg" alt="honey">
        </div>
        """
        
        extraction_prompt = f"""Extract product information from this HTML and return ONLY a valid JSON object.

Required JSON format:
{{
  "title": "product name here",
  "price": "price with currency",
  "image_url": "full image URL",
  "product_url": "https://example.com/product"
}}

HTML:
{sample_html}

Return only the JSON object, nothing else."""
        
        try:
            async with session.post(
                f"{llm_url}/api/generate",
                json={
                    "model": model,
                    "prompt": extraction_prompt,
                    "stream": False,
                    "format": "json",
                    "options": {
                        "temperature": 0.1,
                        "num_predict": 500
                    }
                },
                timeout=aiohttp.ClientTimeout(total=60)
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    response = data.get('response', '')
                    print(f"   ✅ Extraction test successful!")
                    print(f"   📝 Raw response: {response}\n")
                    
                    try:
                        parsed = json.loads(response)
                        required = ['title', 'price', 'image_url', 'product_url']
                        has_all = all(field in parsed for field in required)
                        
                        if has_all:
                            print(f"   ✅ All required fields present!")
                            print(f"   📊 Extracted data:")
                            for key, value in parsed.items():
                                print(f"      - {key}: {value}")
                            print()
                        else:
                            missing = [f for f in required if f not in parsed]
                            print(f"   ⚠️  Missing fields: {missing}\n")
                    except json.JSONDecodeError as e:
                        print(f"   ❌ Invalid JSON: {e}")
                        print(f"   This will cause product extraction to fail\n")
                        return False
                else:
                    print(f"   ❌ Extraction test failed with status {resp.status}\n")
                    return False
        except Exception as e:
            print(f"   ❌ Extraction test error: {e}\n")
            return False
        
        print("="*60)
        print("✅ All tests passed! Your Ollama setup is working correctly.")
        print("="*60)
        return True

if __name__ == "__main__":
    asyncio.run(test_ollama_connection())