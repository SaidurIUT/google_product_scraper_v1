# site_crawler.py (ROBUST GENERALIZED VERSION)

import asyncio
from bs4 import BeautifulSoup
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, CacheMode, BrowserConfig
from urllib.parse import urljoin, urlparse, quote_plus
import re
from typing import List, Set, Tuple

class SmartCrawler:
    """
    Generalized web crawler that adapts to any e-commerce site.
    Handles heavy JavaScript sites, bot detection, and various site architectures.
    """
    
    def __init__(self, domain: str, search_term: str, max_products: int = 5):
        self.domain = domain if domain.startswith('http') else f"https://{domain}"
        self.search_term = search_term
        self.max_products = max_products
        self.visited: Set[str] = set()
        self.product_urls: List[str] = []
        
        # Extract base domain for link filtering
        parsed = urlparse(self.domain)
        self.base_domain = parsed.netloc
        
        # If domain doesn't have www, also accept www version
        if not self.base_domain.startswith('www.'):
            self.base_domain_alt = f"www.{self.base_domain}"
        else:
            self.base_domain_alt = self.base_domain.replace('www.', '', 1)
    
    def _is_same_domain(self, url: str) -> bool:
        """Check if URL belongs to the same domain (handles www variations)."""
        netloc = urlparse(url).netloc
        return netloc in [self.base_domain, self.base_domain_alt]
    
    def _should_skip_url(self, url: str) -> bool:
        """Check if URL should be skipped (common non-product pages)."""
        skip_patterns = [
            r'/cart', r'/checkout', r'/account', r'/login', r'/register', r'/sign',
            r'/about', r'/contact', r'/privacy', r'/terms', r'/faq', r'/help',
            r'/category(?:/|$)', r'/categories(?:/|$)', r'/collection(?:/|$)', r'/collections(?:/|$)',
            r'/blog', r'/news', r'/search', r'/tag', r'/author',
            r'/customer', r'/pages(?:/|$)', r'/policy', r'/shipping',
            r'/wishlist', r'/compare', r'/track', r'/support',
            r'/forum', r'/community', r'/press',
            # Homepage patterns
            r'^https?://[^/]+/?$',
            r'^https?://[^/]+/index',
            r'^https?://[^/]+/home',
        ]
        return any(re.search(pattern, url, re.IGNORECASE) for pattern in skip_patterns)
    
    def _extract_product_patterns(self, soup: BeautifulSoup) -> List[str]:
        """
        Intelligently detect product URL patterns from the page.
        """
        patterns = set()
        
        for a in soup.find_all('a', href=True):
            href = a.get('href', '')
            
            if not href or href.startswith('#') or 'javascript:' in href:
                continue
            
            link_text = a.get_text().lower()
            parent_text = a.parent.get_text().lower() if a.parent else ''
            
            product_indicators = ['buy', 'shop', 'add to cart', 'view product', 'quick view', 
                                 'price', 'sale', 'discount', '৳', '$', '€', '£', '₹']
            
            has_indicator = any(ind in link_text or ind in parent_text for ind in product_indicators)
            
            if has_indicator:
                if '/product/' in href:
                    patterns.add(r'/product/[^/]+')
                elif '/products/' in href:
                    patterns.add(r'/products/[^/]+')
                elif '/listing/' in href:  # Etsy-style
                    patterns.add(r'/listing/\d+')
                elif '/item/' in href:
                    patterns.add(r'/item/[^/]+')
                elif '/p/' in href:
                    patterns.add(r'/p/[^/]+')
                elif '/dp/' in href:
                    patterns.add(r'/dp/[A-Z0-9]+')
                elif re.search(r'-p-\d+', href):
                    patterns.add(r'-p-\d+')
                elif '/shop/' in href and len(href.split('/')) > 4:  # /shop/item-name
                    patterns.add(r'/shop/[^/]+')
        
        return list(patterns)
    
    def _is_product_page(self, url: str, soup: BeautifulSoup, page_text: str, learned_patterns: List[str]) -> Tuple[bool, str]:
        """
        Advanced product page detection with multiple heuristics.
        """
        
        # Skip homepage
        parsed = urlparse(url)
        if not parsed.path or parsed.path in ['/', '/index.html', '/index.php', '/home']:
            return False, "Homepage"
        
        reasons = []
        score = 0
        
        # Strategy 1: URL Pattern Matching (30 points)
        common_patterns = [
            r'/product/[^/]+$', r'/products/[^/]+$', r'/item/[^/]+$',
            r'/listing/\d+',  # Etsy
            r'/p/[^/]+$', r'/dp/[A-Z0-9]+', r'/shop/[^/]+/[^/]+',
            r'-p-\d+$', r'/buy/[^/]+$', r'/itm/\d+',  # eBay
        ]
        
        all_patterns = common_patterns + learned_patterns
        
        for pattern in all_patterns:
            if re.search(pattern, url, re.IGNORECASE):
                score += 30
                reasons.append("URL pattern")
                break
        
        # Strategy 2: Price Detection (25 points)
        price_patterns = [
            soup.find(class_=re.compile(r'price', re.I)),
            soup.find(attrs={'itemprop': 'price'}),
            soup.find(attrs={'data-price': True}),
            soup.find('span', class_=re.compile(r'amount|cost|sale', re.I)),
            soup.find(string=re.compile(r'[৳$€£¥₹]\s*[\d,]+(?:\.\d{2})?')),
            soup.find('meta', attrs={'property': 'product:price:amount'}),
        ]
        
        if any(price_patterns):
            score += 25
            reasons.append("price")
        
        # Strategy 3: Product Title/Name (20 points)
        title_patterns = [
            soup.find('h1', class_=re.compile(r'product|title|name|listing', re.I)),
            soup.find(attrs={'itemprop': 'name'}),
            soup.find(id=re.compile(r'product.*title|product.*name|listing.*title', re.I)),
            soup.find('meta', attrs={'property': 'og:title'}),
        ]
        
        if any(title_patterns):
            score += 20
            reasons.append("title")
        
        # Strategy 4: Add to Cart Button (15 points)
        cart_patterns = [
            soup.find(string=re.compile(r'add to (cart|bag|basket)|buy now|purchase|order now|add to list', re.I)),
            soup.find('button', class_=re.compile(r'cart|buy|purchase|add.*cart', re.I)),
            soup.find(id=re.compile(r'add.*cart|buy.*button', re.I)),
            soup.find('form', class_=re.compile(r'cart|product', re.I)),
        ]
        
        if any(cart_patterns):
            score += 15
            reasons.append("cart")
        
        # Strategy 5: Product Images (10 points)
        image_patterns = [
            soup.find('img', class_=re.compile(r'product.*image|main.*image|listing.*image', re.I)),
            soup.find(attrs={'itemprop': 'image'}),
            soup.find('div', class_=re.compile(r'product.*gallery|image.*gallery', re.I)),
        ]
        
        if any(image_patterns):
            score += 10
            reasons.append("image")
        
        # Strategy 6: Structured Data (10 points)
        structured_data = soup.find('script', attrs={'type': 'application/ld+json'})
        if structured_data and structured_data.string and 'Product' in structured_data.string:
            score += 10
            reasons.append("schema")
        
        # Strategy 7: Product-specific elements
        if soup.find(class_=re.compile(r'sku|product.*id', re.I)):
            score += 5
            reasons.append("SKU")
        
        if soup.find(class_=re.compile(r'stock|availability', re.I)):
            score += 5
            reasons.append("stock")
        
        if soup.find(class_=re.compile(r'rating|review', re.I)):
            score += 5
            reasons.append("reviews")
        
        is_product = score >= 60
        reason_str = f"{score}/100: {', '.join(reasons)}" if reasons else f"{score}/100"
        return is_product, reason_str
    
    async def _try_search_page(self, crawler: AsyncWebCrawler, run_cfg: CrawlerRunConfig) -> List[str]:
        """Try to use site's search functionality."""
        search_urls = [
            f"{self.domain}/search?q={quote_plus(self.search_term)}",
            f"{self.domain}/search?query={quote_plus(self.search_term)}",
            f"{self.domain}/s?k={quote_plus(self.search_term)}",
            f"{self.domain}/?s={quote_plus(self.search_term)}",
        ]
        
        print(f"   🔍 Strategy 1: Trying site search...")
        
        for search_url in search_urls:
            try:
                print(f"      Trying: {search_url}")
                result = await crawler.arun(url=search_url, config=run_cfg)
                
                if result.success:
                    soup = BeautifulSoup(result.html, 'lxml')
                    
                    links = []
                    for a in soup.find_all('a', href=True):
                        href = urljoin(search_url, a.get('href'))
                        if self._is_same_domain(href) and not self._should_skip_url(href):
                            # Check if this might be a product link
                            if any(pattern in href for pattern in ['/product', '/item', '/p/', '/dp/', '/listing']):
                                clean_href = href.split('?')[0].split('#')[0]
                                links.append(clean_href)
                    
                    if links:
                        unique_links = list(dict.fromkeys(links))[:self.max_products]
                        print(f"      ✅ Found {len(unique_links)} product links")
                        return unique_links
                        
            except Exception as e:
                print(f"      ⚠️  Failed: {str(e)[:80]}")
                continue
        
        print(f"      ❌ Search strategy failed")
        return []
    
    async def crawl(self) -> List[str]:
        """Main crawling logic with multiple strategies."""
        print(f"🕷️  Smart Crawling: {self.domain}")
        print(f"   Search term: '{self.search_term}'")
        print(f"   Target: {self.max_products} products\n")
        
        browser_cfg = BrowserConfig(
            headless=True,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
            },
            viewport={"width": 1920, "height": 1080},
        )
        
        run_cfg = CrawlerRunConfig(
            cache_mode=CacheMode.BYPASS,
            page_timeout=30000,  # Increased timeout
            wait_until="domcontentloaded",  # Less strict than networkidle
            delay_before_return_html=2000,  # Wait 2s for JS to render
        )
        
        async with AsyncWebCrawler(config=browser_cfg) as crawler:
            
            # Strategy 1: Try site's search feature
            search_results = await self._try_search_page(crawler, run_cfg)
            if search_results:
                return search_results
            
            # Strategy 2: BFS Crawl from homepage
            print(f"   🕸️  Strategy 2: BFS crawl from homepage...")
            
            to_visit = [self.domain]
            learned_patterns = []
            page_count = 0
            max_pages = 30  # Reduced for efficiency
            
            while to_visit and len(self.product_urls) < self.max_products and page_count < max_pages:
                url = to_visit.pop(0)
                
                if url in self.visited or self._should_skip_url(url):
                    continue
                
                self.visited.add(url)
                page_count += 1
                
                print(f"\n   [{page_count}] Crawling: {url[:80]}...")
                
                try:
                    result = await crawler.arun(url=url, config=run_cfg)
                    
                    if not result.success:
                        print(f"      ❌ Failed to fetch")
                        continue
                    
                    soup = BeautifulSoup(result.html, 'lxml')
                    page_text = soup.get_text().lower()
                    
                    # Learn patterns from homepage
                    if page_count == 1:
                        learned_patterns = self._extract_product_patterns(soup)
                        if learned_patterns:
                            print(f"      📚 Learned: {learned_patterns[:3]}")
                    
                    # Check for search term
                    contains_term = self.search_term.lower() in page_text
                    
                    if contains_term:
                        print(f"      ✓ Contains '{self.search_term}'")
                        
                        is_product, reason = self._is_product_page(url, soup, page_text, learned_patterns)
                        
                        if is_product:
                            self.product_urls.append(url)
                            print(f"      ✅ PRODUCT! ({len(self.product_urls)}/{self.max_products}) [{reason}]")
                        else:
                            print(f"      ℹ️  Not product [{reason}]")
                    else:
                        print(f"      ✗ No '{self.search_term}'")
                    
                    # Extract links
                    if len(self.product_urls) < self.max_products:
                        new_links = 0
                        for a in soup.find_all('a', href=True)[:100]:  # Limit to first 100 links
                            href = urljoin(url, a.get('href', ''))
                            clean_url = href.split('#')[0]
                            
                            # Keep some query params that might be important
                            # but remove tracking params
                            if '?' in clean_url:
                                base, params = clean_url.split('?', 1)
                                # Keep params that look product-related
                                if not any(track in params.lower() for track in ['utm_', 'ref=', 'src=']):
                                    clean_url = clean_url
                                else:
                                    clean_url = base
                            
                            if self._is_same_domain(clean_url):
                                if clean_url not in self.visited and clean_url not in to_visit:
                                    # Prioritize product-like URLs
                                    if any(p in clean_url for p in ['/product', '/item', '/shop/', '/p/', '/listing']):
                                        to_visit.insert(0, clean_url)
                                    else:
                                        to_visit.append(clean_url)
                                    new_links += 1
                                    
                                    if new_links >= 20:  # Limit links per page
                                        break
                        
                        if new_links:
                            print(f"      🔗 +{new_links} links")
                    
                except Exception as e:
                    print(f"      ⚠️  Error: {str(e)[:100]}")
                
                await asyncio.sleep(1.5)  # Polite delay
            
            print(f"\n   📊 Crawl Summary:")
            print(f"      Pages visited: {page_count}")
            print(f"      Products found: {len(self.product_urls)}")
        
        return self.product_urls


async def crawl_site_directly(domain: str, search_term: str, max_products: int = 5) -> List[str]:
    """Main entry point for generalized crawling."""
    crawler = SmartCrawler(domain, search_term, max_products)
    return await crawler.crawl()