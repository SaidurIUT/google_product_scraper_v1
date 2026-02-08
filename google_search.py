# google_search.py (improved)

import asyncio
import re
import random
from bs4 import BeautifulSoup
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, CacheMode, BrowserConfig

async def get_product_urls_no_api(domain_input: str, query: str):
    """Scrapes Google Search with anti-detection measures."""
    clean_domain = re.sub(r'^https?://(www\.)?', '', domain_input).split('/')[0]
    google_url = f"https://www.google.com/search?q=site:{clean_domain}+{query}&num=10"
    
    print(f"🌐 Searching Google for: site:{clean_domain} {query}")

    # Rotate user agents
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0"
    ]
    
    browser_cfg = BrowserConfig(
        headless=True,  # Try headless=False if still blocked
        headers={
            "User-Agent": random.choice(user_agents),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        },
        viewport={"width": 1920, "height": 1080},
        extra_args=[
            '--disable-blink-features=AutomationControlled',
            '--disable-dev-shm-usage',
            '--no-sandbox'
        ]
    )
    
    run_cfg = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        page_timeout=30000,
        wait_until="networkidle"
    )

    # Add random delay before searching
    await asyncio.sleep(random.uniform(2, 5))

    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        result = await crawler.arun(url=google_url, config=run_cfg)
        
        if not result.success:
            print("❌ Failed to reach Google.")
            print("💡 Try: headless=False, use a VPN, or switch to SerpAPI")
            return []

        soup = BeautifulSoup(result.html, 'lxml')
        
        # Debug: save HTML to check what you're getting
        with open('google_response.html', 'w', encoding='utf-8') as f:
            f.write(result.html)
        print("   📄 Saved response to google_response.html")
        
        links = []
        
        # Multiple selectors for Google results
        selectors = [
            'div.yuRUbf > a',  # Main results
            'a[jsname="UWckNb"]',  # Alternative
            'div.g a'  # Fallback
        ]
        
        for selector in selectors:
            for a_tag in soup.select(selector):
                href = a_tag.get('href', '')
                if href.startswith('http') and clean_domain in href and 'google.com' not in href:
                    links.append(href)
        
        # Also try data-href attributes
        for elem in soup.find_all(attrs={"data-href": True}):
            href = elem['data-href']
            if href.startswith('http') and clean_domain in href:
                links.append(href)
        
        unique_links = list(dict.fromkeys(links))
        
        if not unique_links:
            print("⚠️  No links found. Check google_response.html for CAPTCHA or blocking")
        
        return unique_links[:5]