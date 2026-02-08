```

## How It Works - Visual Explanation
```
┌─────────────────────────────────────────────────────────────┐
│  STEP 1: DIRECT SITE CRAWLING (No Google needed!)          │
└─────────────────────────────────────────────────────────────┘

1. Start at Homepage
   ┌──────────────────┐
   │ ghorerbazar.com  │ ← Start here
   └────────┬─────────┘
            │
            ├─ Extract all links on this page
            │  (shop/honey-1, about, contact, shop/ghee-2...)
            │
            v
   ┌────────────────────────────────────────┐
   │ Queue of URLs to Visit                 │
   │ [shop/honey-1, shop/ghee-2, about...] │
   └────────────────────────────────────────┘

2. Visit Each Page (BFS - Breadth First Search)
   
   For each URL:
   ┌──────────────────────────────────┐
   │ Visit: shop/honey-1              │
   └──────────────────────────────────┘
            │
            ├─ Check: Does page text contain "honey"? ✅
            ├─ Check: Is URL pattern like /shop/, /product/? ✅
            ├─ Check: Has price element? ✅
            ├─ Check: Has "add to cart" button? ✅
            │
            v
   ┌──────────────────────────────────┐
   │ ✅ This is a PRODUCT PAGE!       │
   │ Add to results list              │
   └──────────────────────────────────┘

3. Skip Non-Product Pages
   
   ┌──────────────────────────────────┐
   │ Visit: /about                    │
   └──────────────────────────────────┘
            │
            ├─ URL contains "/about" → SKIP ⏭️
            
   ┌──────────────────────────────────┐
   │ Visit: shop/ghee-2               │
   └──────────────────────────────────┘
            │
            ├─ Contains "ghee" not "honey" → SKIP ❌

4. Continue Until:
   - Found enough products (max_products = 5)
   - OR visited too many pages (30 page limit)
   - OR no more links to explore

Result: List of 5 product URLs containing "honey"

┌─────────────────────────────────────────────────────────────┐
│  STEP 2: LLM EXTRACTION (Same as before)                    │
└─────────────────────────────────────────────────────────────┘

For each product URL:
   ┌──────────────────────────────────┐
   │ shop/honey-1                     │
   └──────────────────────────────────┘
            │
            ├─ Fetch full HTML
            ├─ Clean HTML (remove nav, footer, scripts)
            ├─ Send to Ollama LLM with prompt
            │
            v
   ┌──────────────────────────────────┐
   │ LLM extracts:                    │
   │ - Title: "Sundarban Honey 500g"  │
   │ - Price: "৳850"                  │
   │ - Image: "https://..."           │
   └──────────────────────────────────┘
            │
            v
   ┌──────────────────────────────────┐
   │ Save to CSV                      │
   └──────────────────────────────────┘