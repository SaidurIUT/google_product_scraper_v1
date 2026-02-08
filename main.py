# main.py (UPDATED - No special cases)

import asyncio
import sys
import pandas as pd
import os
from site_crawler import crawl_site_directly
from extractor import ProductExtractor

async def main():
    print("="*80)
    print("🤖 UNIVERSAL PRODUCT SCRAPER")
    print("   Works with ANY e-commerce website")
    print("="*80)
    
    # Check environment
    llm_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    model = os.getenv("OLLAMA_MODEL", "llama3")
    print(f"\n🔧 LLM: {model} at {llm_url}")
    
    if len(sys.argv) < 3:
        print("\n📖 Usage: python main.py <website> <search_term> [max_products]")
        print("\n💡 Examples:")
        print("   python main.py ghorerbazar.com honey 5")
        print("   python main.py etsy.com handmade 10")
        print("   python main.py ebay.com laptop 5")
        print("   python main.py https://www.target.com toys")
        return

    target_site = sys.argv[1]
    search_query = sys.argv[2]
    max_products = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    
    print(f"\n🎯 Target: {target_site}")
    print(f"🔍 Search: '{search_query}'")
    print(f"📊 Max Products: {max_products}")
    print("="*80)
    
    # STEP 1: Find Products
    print(f"\n{'='*80}")
    print(f"STEP 1: INTELLIGENT SITE CRAWL")
    print(f"{'='*80}\n")
    
    urls = await crawl_site_directly(target_site, search_query, max_products)
    
    if not urls:
        print(f"\n{'='*80}")
        print("❌ NO PRODUCTS FOUND")
        print(f"{'='*80}")
        print("\n💡 Possible reasons:")
        print("   • Search term doesn't match any products")
        print("   • Site uses heavy JavaScript (try headless=False)")
        print("   • Site blocks bots (needs more advanced techniques)")
        print("   • Products are behind login/authentication")
        print("\n🔧 Try:")
        print("   1. Different search term")
        print("   2. Check if site is accessible")
        print("   3. Use browser DevTools to inspect product pages")
        return

    print(f"\n{'='*80}")
    print(f"✅ FOUND {len(urls)} PRODUCT(S)")
    print(f"{'='*80}\n")
    
    for i, url in enumerate(urls, 1):
        print(f"   {i}. {url}")
    
    # STEP 2: Extract Details
    print(f"\n{'='*80}")
    print(f"STEP 2: LLM EXTRACTION")
    print(f"{'='*80}\n")
    
    extractor = ProductExtractor()
    all_products = []
    
    for i, url in enumerate(urls, 1):
        print(f"[{i}/{len(urls)}] Extracting: {url}")
        details = await extractor.scrape_details(url)
        
        if details:
            all_products.append(details)
            print(f"   ✅ {details.get('title', 'N/A')[:60]}\n")
        else:
            print(f"   ❌ Extraction failed\n")
        
        await asyncio.sleep(1)

    # STEP 3: Results
    print(f"{'='*80}")
    print(f"FINAL RESULTS")
    print(f"{'='*80}\n")
    
    if all_products:
        df = pd.DataFrame(all_products)
        pd.set_option('display.max_colwidth', 60)
        print(df.to_string(index=False))
        
        # Save
        safe_domain = target_site.replace('https://', '').replace('http://', '').replace('.', '_').replace('/', '_')
        output_file = f"{safe_domain}_{search_query}_products.csv"
        df.to_csv(output_file, index=False)
        
        print(f"\n💾 Saved: {output_file}")
        print(f"📈 Success Rate: {len(all_products)}/{len(urls)} ({100*len(all_products)/len(urls):.0f}%)")
    else:
        print("❌ No data extracted")
        print("\n💡 LLM extraction failed. Check:")
        print("   • Ollama is running: ollama serve")
        print("   • Model is loaded: ollama list")
        print("   • Test: python test_ollama.py")
    
    print("="*80)

if __name__ == "__main__":
    asyncio.run(main())