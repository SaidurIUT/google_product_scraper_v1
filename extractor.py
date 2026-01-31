# extractor.py

import json
import aiohttp
import os
import re
from bs4 import BeautifulSoup
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, CacheMode, BrowserConfig

class ProductExtractor:
    def __init__(self):
        self.llm_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        model_full = os.getenv("OLLAMA_MODEL", "llama3")
        self.model = model_full.replace("ollama/", "")
        print(f"🤖 Initializing ProductExtractor with model: {self.model} at {self.llm_url}")

    def _clean_json_string(self, text):
        """Helper to find and clean the JSON block from reasoning model noise."""
        if not text or not text.strip():
            return None
            
        try:
            # Remove markdown code blocks
            text = re.sub(r'```json\s*', '', text)
            text = re.sub(r'```\s*', '', text)
            
            # Try to find JSON object
            match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text, re.DOTALL)
            if match:
                return match.group(0).strip()
            
            # If no match, try to return the whole thing cleaned up
            return text.strip()
        except Exception as e:
            print(f"      ⚠️  JSON cleaning error: {e}")
            return None

    async def scrape_details(self, url: str):
        """Scrape product details from a URL using LLM extraction."""
        async with AsyncWebCrawler(config=BrowserConfig(headless=True)) as crawler:
            result = await crawler.arun(url=url, config=CrawlerRunConfig(cache_mode=CacheMode.BYPASS))
            
            if not result.success:
                print(f"      ⚠️  Failed to fetch {url}")
                return None
            
            soup = BeautifulSoup(result.html, 'lxml')
            
            # Remove noise
            for tag in soup(['nav', 'footer', 'script', 'style', 'header', 'aside', 'iframe', 'noscript']):
                tag.decompose()
            
            # Get clean HTML (limit to 8000 chars to avoid token limits)
            html_content = str(soup.body)[:8000] if soup.body else str(soup)[:8000]
            
            # Simpler, more direct prompt
            prompt = f"""Extract product information from this HTML and return ONLY a valid JSON object.

Required JSON format:
{{
  "title": "product name here",
  "price": "price with currency",
  "image_url": "full image URL",
  "product_url": "{url}"
}}

HTML:
{html_content}

Return only the JSON object, nothing else."""

            async with aiohttp.ClientSession() as session:
                try:
                    # Make request to Ollama
                    payload = {
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False,
                        "format": "json",
                        "options": {
                            "temperature": 0.1,
                            "num_predict": 500
                        }
                    }
                    
                    async with session.post(
                        f"{self.llm_url}/api/generate",
                        json=payload,
                        timeout=aiohttp.ClientTimeout(total=120)
                    ) as resp:
                        
                        if resp.status != 200:
                            print(f"      ⚠️  Ollama returned status {resp.status}")
                            return None
                        
                        data = await resp.json()
                        raw_response = data.get('response', '')
                        
                        # Debug: print what we got
                        print(f"      📝 Raw LLM response preview: {raw_response[:200]}")
                        
                        if not raw_response or not raw_response.strip():
                            print(f"      ⚠️  Empty response from LLM")
                            return None
                        
                        # Clean and parse JSON
                        json_str = self._clean_json_string(raw_response)
                        
                        if not json_str:
                            print(f"      ⚠️  Could not extract JSON from response")
                            return None
                        
                        # Try to parse
                        try:
                            parsed = json.loads(json_str)
                            
                            # Validate required fields
                            required_fields = ['title', 'price', 'image_url', 'product_url']
                            if all(field in parsed for field in required_fields):
                                print(f"      ✅ Successfully extracted: {parsed.get('title', 'N/A')}")
                                return parsed
                            else:
                                print(f"      ⚠️  Missing required fields in JSON: {parsed}")
                                return None
                                
                        except json.JSONDecodeError as je:
                            print(f"      ⚠️  JSON parse error: {je}")
                            print(f"      📄 Attempted to parse: {json_str[:300]}")
                            return None
                            
                except asyncio.TimeoutError:
                    print(f"      ⚠️  Timeout waiting for LLM response")
                    return None
                except Exception as e:
                    print(f"      ⚠️  Extraction error for {url}: {str(e)}")
                    return None