import sys
sys.path.insert(0, '/Volumes/SamsungT7/gen/Library/Mobile Documents/com~apple~CloudDocs/Works/Dev/AI/CodeBountyFactory/MacRefurbBot')

from macs_refurb_bot import fetch_page, get_products_with_ram, COUNTRIES

region = 'de'
country = next(c for c in COUNTRIES if c['code'] == region)
url = f"https://www.apple.com{country['url_path']}/shop/refurbished/mac/mac-studio"

print(f"Testing URL: {url}")

content = fetch_page(url)
if content:
    page_text = content.lower()
    kw_list = ['studio', 'macbook-pro']
    matched_keywords = [kw for kw in kw_list if kw.lower() in page_text]
    print(f"Matched keywords: {matched_keywords}")

    if matched_keywords:
        products = get_products_with_ram(content, 64)
        print(f"Products found: {len(products) if products else 0}")
        if products:
            for p in products[:3]:
                print(f"  - {p['model']}: {p['ram']} RAM, {p['capacity']} SSD, {p.get('price', 'N/A')} EUR")
else:
    print("Failed to fetch")