import requests
import re
import json

URL = "https://www.apple.com/de/shop/refurbished/mac/mac-mini"

def fetch_mac_mini_rams():
    response = requests.get(URL, timeout=10)
    print(f"Status: {response.status_code}")

    match = re.search(r'window\.REFURB_GRID_BOOTSTRAP\s*=\s*(\{.*?\});', response.text, re.DOTALL)
    if not match:
        print("No REFURB_GRID_BOOTSTRAP found")
        return

    data = json.loads(match.group(1))

    print("\n--- All Mac Mini Products ---")
    for tile in data.get('tiles', []):
        dims = tile.get('filters', {}).get('dimensions', {})
        model = dims.get('refurbClearModel', '')
        if model == 'macmini':
            title = tile.get('title', 'Unknown')[:70]
            ram = dims.get('tsMemorySize', 'unknown')
            year = dims.get('dimensionRelYear', 'unknown')
            capacity = dims.get('dimensionCapacity', 'unknown')
            print(f"RAM: {ram:>6} | {capacity:>7} | {year} | {title}")

    print("\n--- RAM Summary ---")
    rams = {}
    for tile in data.get('tiles', []):
        dims = tile.get('filters', {}).get('dimensions', {})
        if dims.get('refurbClearModel') == 'macmini':
            ram = dims.get('tsMemorySize', 'unknown')
            rams[ram] = rams.get(ram, 0) + 1

    for ram, count in sorted(rams.items()):
        print(f"  {ram}: {count} items")

if __name__ == "__main__":
    fetch_mac_mini_rams()