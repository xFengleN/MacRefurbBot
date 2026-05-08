import sys
sys.path.insert(0, '/Volumes/SamsungT7/gen/Library/Mobile Documents/com~apple~CloudDocs/Works/Dev/AI/CodeBountyFactory/MacRefurbBot')

from new_macs_refurb_bot import fetch_page, get_products_with_ram

url = "https://www.apple.com/de/shop/refurbished/mac/mac-studio"
content = fetch_page(url)
if content:
    products = get_products_with_ram(content, min_ram_gb=64)
    if products:
        print(f"--- Products with >= 64GB RAM ({len(products)} found) ---")
        for p in products:
            print(f"  {p['model']:>12} | {p['ram']:>6} | {p['capacity']:>7} | {p['year']} | {p['title']}")
    else:
        print("No products with >= 64GB RAM found")
else:
    print("Failed to fetch")