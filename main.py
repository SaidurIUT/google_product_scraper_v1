# main.py

import asyncio
import sys
import pandas as pd
import os
from google_search import get_product_urls_no_api
from extractor import ProductExtractor

async def main():
    # Check environment variables
    print("🔧 Checking environment setup...")
    llm_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    model = os.getenv("OLLAMA_MODEL", "llama3")
    print(f"   LLM URL: {llm_url}")
    print(f"   Model: {model}\n")
    
    if len(sys.argv) < 3:
        print("Usage: python main.py <site> <query>")
        print("Example: python main.py ghorerbazar.com honey")
        return

    target_site = sys.argv[1]
    search_query = sys.argv[2]
    
    print(f"🔍 Step 1: Searching Google for '{search_query}' links on {target_site}...")
    
    # Get URLs from Google search
    urls = await get_product_urls_no_api(target_site, search_query)
    
    if not urls:
        print("❌ No URLs found. Google might be blocking the request or no results exist.")
        return

    print(f"✅ Found {len(urls)} links.\n")
    print(f"📋 URLs to scrape:")
    for i, url in enumerate(urls, 1):
        print(f"   {i}. {url}")
    
    print(f"\n🤖 Step 2: Extracting product details with LLM...")
    
    extractor = ProductExtractor()
    all_products = []
    
    for i, url in enumerate(urls, 1):
        # Skip common non-product pages
        skip_patterns = ['/cart', '/checkout', '/my-account', '/category', '/collections']
        if any(pattern in url.lower() for pattern in skip_patterns):
            print(f"\n[{i}/{len(urls)}] ⏭️  Skipping non-product page: {url}")
            continue
        
        print(f"\n[{i}/{len(urls)}] 📥 Scraping: {url}")
        details = await extractor.scrape_details(url)
        
        if details:
            all_products.append(details)
        else:
            print(f"      ❌ Failed to extract product details")
        
        # Small delay to be nice to the server
        await asyncio.sleep(1)

    print("\n" + "="*80)
    if all_products:
        print(f"✅ Successfully extracted {len(all_products)} product(s):\n")
        df = pd.DataFrame(all_products)
        pd.set_option('display.max_colwidth', 60)
        pd.set_option('display.width', 120)
        print(df.to_string(index=False))
        
        # Save to CSV
        output_file = f"{target_site.replace('.', '_')}_{search_query}_products.csv"
        df.to_csv(output_file, index=False)
        print(f"\n💾 Saved to: {output_file}")
    else:
        print("❌ Failed to extract data from any of the discovered links.")
        print("\n🔍 Troubleshooting tips:")
        print("   1. Make sure Ollama is running: ollama serve")
        print("   2. Verify your model is available: ollama list")
        print("   3. Check environment variables:")
        print(f"      OLLAMA_BASE_URL={llm_url}")
        print(f"      OLLAMA_MODEL={model}")
        print("   4. Test Ollama directly: curl http://localhost:11434/api/tags")
    
    print("="*80)

if __name__ == "__main__":
    asyncio.run(main())