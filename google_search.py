# google_search.py

import asyncio
import re
from bs4 import BeautifulSoup
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, CacheMode, BrowserConfig

async def get_product_urls_no_api(domain_input: str, query: str):
    """Scrapes Google Search results directly without an API key."""
    # Clean domain: remove protocol and www
    clean_domain = re.sub(r'^https?://(www\.)?', '', domain_input).split('/')[0]
    google_url = f"https://www.google.com/search?q=site:{clean_domain}+{query}"
    
    print(f"🌐 Searching Google for: site:{clean_domain} {query}")

    # Use a real User-Agent to look less like a bot
    browser_cfg = BrowserConfig(
        headless=False,
        headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}
    )
    
    run_cfg = CrawlerRunConfig(cache_mode=CacheMode.BYPASS)

    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        result = await crawler.arun(url=google_url, config=run_cfg)
        
        if not result.success:
            print("❌ Failed to reach Google. You might be temporary blocked/CAPTCHA'd.")
            return []

        soup = BeautifulSoup(result.html, 'lxml')
        links = []
        
        # Google search result links are usually inside 'a' tags within 'div.g' or 'div.tF2Cxc'
        # We look for all links and filter those that match your domain
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            # Filter for links that belong to the target domain and aren't Google-internal
            if clean_domain in href and "google.com" not in href and href.startswith('http'):
                # Clean Google redirect parameters if present
                clean_href = href.split('&')[0].split('?url=')[-1]
                links.append(clean_href)
        
        unique_links = list(dict.fromkeys(links))
        return unique_links[:5] # Return top 5