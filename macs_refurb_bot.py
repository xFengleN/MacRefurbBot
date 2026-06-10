import time
import requests
import threading
import json
from bs4 import BeautifulSoup
import argparse
import os
import logging
from datetime import datetime
import re
import json

# Configuration
COUNTRIES = [
    {'code': 'be', 'name': 'Belgium', 'url_path': '/be-nl'},
    {'code': 'de', 'name': 'Germany', 'url_path': '/de'},
    {'code': 'fr', 'name': 'France', 'url_path': '/fr'},
    {'code': 'nl', 'name': 'Netherlands', 'url_path': '/nl'},
    {'code': 'it', 'name': 'Italy', 'url_path': '/it'},
    {'code': 'ch-de', 'name': 'Switzerland', 'url_path': '/ch-de'},
    {'code': 'es', 'name': 'Spain', 'url_path': '/es'},
    {'code': 'us', 'name': 'United States', 'url_path': ''},
]
DEFAULT_COUNTRY = 'de'
KEYWORD = "studio"
KEYWORD_CHOICES = ['studio', 'macbook-pro']

DEFAULT_CHECK_INTERVAL = 30
DEFAULT_HEARTBEAT_INTERVAL = 1
DEFAULT_LOG_DIR = "./logs"

FX_RATES_TO_DKK = {
    'EUR': 7.45,
    'USD': 6.85,
    'CHF': 7.95,
    'GBP': 8.75,
}

_fx_rates_cache = None
_fx_cache_time = 0
FX_CACHE_TTL = 3600

logger = logging.getLogger(__name__)


def get_fx_rates_to_dkk():
    global _fx_rates_cache, _fx_cache_time
    now = time.time()
    if _fx_rates_cache and (now - _fx_cache_time) < FX_CACHE_TTL:
        return _fx_rates_cache
    try:
        resp = requests.get(
            "https://api.frankfurter.dev/v1/latest?base=EUR&symbols=USD,CHF,GBP,DKK",
            timeout=5
        )
        if resp.status_code == 200:
            data = resp.json()
            rates = data.get('rates', {})
            _fx_rates_cache = {
                'EUR': 1.0,
                'USD': rates.get('USD', 6.85),
                'CHF': rates.get('CHF', 7.95),
                'GBP': rates.get('GBP', 8.75),
                'DKK': rates.get('DKK', 7.45),
            }
            _fx_cache_time = now
            logger.info(f"FX rates updated: {_fx_rates_cache}")
            return _fx_rates_cache
    except Exception as e:
        logger.warning(f"Failed to fetch FX rates: {e}")
    return {
        'EUR': 1.0,
        'USD': 6.85,
        'CHF': 7.95,
        'GBP': 8.75,
    }


def setup_logging(enable_logging, log_dir=DEFAULT_LOG_DIR):
    if enable_logging:
        os.makedirs(log_dir, exist_ok=True)
        log_file = os.path.join(log_dir, f"bot_{datetime.now().strftime('%Y%m%d')}.log")
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        logger.info(f"Logging enabled to {log_dir}")
    else:
        logging.basicConfig(level=logging.CRITICAL)


def log(message, level='info'):
    print(message)
    if level == 'info':
        logger.info(message)
    elif level == 'error':
        logger.error(message)
    elif level == 'warning':
        logger.warning(message)


def fetch_page(url):
    log(f"Fetching {url}...")
    response = requests.get(url, timeout=10)
    log(f"Received response with status code: {response.status_code}")
    if response.status_code == 200:
        return response.text
    else:
        log(f"Failed to fetch {url}")
        return None


def parse_content(content, keyword):
    log("Parsing content...")
    soup = BeautifulSoup(content, 'html.parser')
    text = soup.get_text().lower()
    if keyword.lower() in text:
        return True
    else:
        log(f"Keyword '{keyword}' not found in the content.")
        return False


def get_products_with_ram(content, min_ram_gb=64, keyword_filter=None):
    match = re.search(r'window\.REFURB_GRID_BOOTSTRAP\s*=\s*(\{.*?\});', content, re.DOTALL)
    if not match:
        return None

    try:
        data = json.loads(match.group(1))
    except json.JSONDecodeError:
        return None

    def parse_ram(ram_str):
        if not ram_str:
            return 0
        ram_str = ram_str.lower()
        if 'gb' in ram_str:
            return int(ram_str.replace('gb', ''))
        if 'tb' in ram_str:
            return int(ram_str.replace('tb', '')) * 1024
        return 0

    specs = []

    keyword_model_map = {
        'studio': 'macstudio',
        'macbook-pro': 'macbookpro'
    }

    for tile in data.get('tiles', []):
        dims = tile.get('filters', {}).get('dimensions', {})
        model = dims.get('refurbClearModel', '')

        if keyword_filter:
            target_model = keyword_model_map.get(keyword_filter, '')
            if target_model and model != target_model:
                continue

        ram = dims.get('tsMemorySize', '')
        capacity = dims.get('dimensionCapacity', '')
        year = dims.get('dimensionRelYear', '')
        screen = dims.get('dimensionScreensize', '')
        title = tile.get('title', '')[:50]

        chip = ''
        title_full = tile.get('title', '').replace('\xa0', ' ')
        if 'M4 Max' in title_full:
            chip = 'M4 Max'
        elif 'M4 Pro' in title_full:
            chip = 'M4 Pro'
        elif 'M4' in title_full:
            chip = 'M4'
        elif 'M3 Ultra' in title_full:
            chip = 'M3 Ultra'
        elif 'M3 Max' in title_full:
            chip = 'M3 Max'
        elif 'M3 Pro' in title_full:
            chip = 'M3 Pro'
        elif 'M3' in title_full:
            chip = 'M3'
        elif 'M2 Ultra' in title_full:
            chip = 'M2 Ultra'
        elif 'M2 Max' in title_full:
            chip = 'M2 Max'
        elif 'M2 Pro' in title_full:
            chip = 'M2 Pro'
        elif 'M2' in title_full:
            chip = 'M2'
        elif 'M1 Ultra' in title_full:
            chip = 'M1 Ultra'
        elif 'M1 Max' in title_full:
            chip = 'M1 Max'
        elif 'M1 Pro' in title_full:
            chip = 'M1 Pro'
        elif 'M1' in title_full:
            chip = 'M1'

        price_data = tile.get('price', {})
        currency = price_data.get('priceCurrency', 'EUR') if price_data else 'EUR'
        price = price_data.get('currentPrice', {}).get('raw_amount', '') if price_data else ''
        if price:
            try:
                rates = get_fx_rates_to_dkk()
                price_val = float(price)
                price_fmt = f"{price_val:,.0f} {currency}"
                if currency == 'DKK':
                    price_dkk = f"{price_val:,.0f}"
                else:
                    price_dkk = f"{round(price_val * rates.get(currency) * rates.get('DKK')):,}"
                price_str = f"{price_fmt} ({price_dkk} DKK)"
            except (ValueError, TypeError):
                price_str = f"{price} {currency}"
        else:
            price_str = 'N/A'

        ram_gb = parse_ram(ram)
        if ram_gb >= min_ram_gb:
            specs.append({
                'model': model,
                'ram': ram,
                'capacity': capacity,
                'year': year,
                'title': title,
                'price': price_str,
                'chip': chip,
                'screen': screen
            })

    return specs if specs else None


def send_notification(body):
    url = "https://ntfy.sh/g_mac_bot"
    headers = {'Content-Type': 'text/plain'}
    response = requests.post(url, data=body, headers=headers)
    if response.status_code == 200:
        log("Notification sent successfully")
    else:
        log(f"Failed to send notification: {response.status_code}")


def main():
    parser = argparse.ArgumentParser(
        description='Mac Refurbished Bot - Monitor Apple refurbished store for Mac Studio/MacBook Pro',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f'''Examples:
  python macs_refurb_bot.py                          # Default: Germany, Mac Studio, 64GB min
  python macs_refurb_bot.py -k studio                # Search for Mac Studio
  python macs_refurb_bot.py -k macbook-pro           # Search for MacBook Pro
  python macs_refurb_bot.py -r de fr                 # Check Germany and France
  python macs_refurb_bot.py -r all                   # Check all regions
  python macs_refurb_bot.py -r all -l                # All regions with logging
  python macs_refurb_bot.py -m 32 -i 10              # 32GB min RAM, 10min interval
  python macs_refurb_bot.py -sum 6                   # Summary every 6 hours
  python macs_refurb_bot.py -b 2 -sum 12             # Heartbeat every 2hr, summary every 12hr
'''
    )
    parser.add_argument('-i', '--interval', type=int, default=DEFAULT_CHECK_INTERVAL,
                        help=f'Check interval in minutes (default: {DEFAULT_CHECK_INTERVAL})')
    parser.add_argument('-b', '--heartbeat', type=int, default=DEFAULT_HEARTBEAT_INTERVAL,
                        help=f'Heartbeat interval in hours (default: {DEFAULT_HEARTBEAT_INTERVAL})')
    parser.add_argument('-sum', '--summary', type=int, default=None,
                        help='Send summary notification every x hours (default: disabled)')
    parser.add_argument('-l', '--log', action='store_true',
                        help='Enable logging to ./logs folder')
    parser.add_argument('-d', '--logdir', type=str, default=DEFAULT_LOG_DIR,
                        help=f'Log directory (default: {DEFAULT_LOG_DIR})')
    parser.add_argument('-r', '--regions', nargs='+', default=[DEFAULT_COUNTRY],
                        help=f'Regions to check, e.g., -r de fr or -r all. Available: {", ".join(c["code"] for c in COUNTRIES)} (default: {DEFAULT_COUNTRY})')
    parser.add_argument('-m', '--minram', type=int, default=64,
                        help='Minimum RAM in GB to notify (default: 64)')
    parser.add_argument('-k', '--keywords', nargs='+', default=[KEYWORD],
                        choices=list(set(KEYWORD_CHOICES)),
                        help=f'Keywords to search for: "studio" (Mac Studio), "macbook-pro" (MacBook Pro). Can specify multiple, e.g., -k studio macbook-pro (default: {KEYWORD})')
    args = parser.parse_args()

    if 'all' in args.regions:
        regions = [c['code'] for c in COUNTRIES]
    else:
        regions = [r for r in args.regions if any(c['code'] == r for c in COUNTRIES)]
    if not regions:
        regions = [DEFAULT_COUNTRY]

    setup_logging(args.log, args.logdir)
    log(f"Bot is starting... (check interval: {args.interval}min, heartbeat: {args.heartbeat}hr, keywords: {args.keywords}, min RAM: {args.minram}GB, regions: {regions}, summary: {'disabled' if args.summary is None else f'every {args.summary}hr'})")

    interval_sec = args.interval * 60
    heartbeat_sec = args.heartbeat * 3600
    summary_sec = args.summary * 3600 if args.summary else None

    last_summary_time = time.time()
    cycle_count = 0
    summary_counts = {kw: 0 for kw in args.keywords}

    def heartbeat_loop():
        log("Heartbeat thread started.")
        while True:
            time.sleep(heartbeat_sec)
            log("Heartbeat tick.")
            send_notification(f"Heartbeat - Bot is alive (checked {regions} every {args.interval}min)")

    heartbeat_thread = threading.Thread(target=heartbeat_loop, daemon=True)
    heartbeat_thread.start()

    last_heartbeat = time.time()

    startup_kw = ", ".join(["Mac Studio" if kw == "studio" else "MacBook Pro" for kw in args.keywords])
    startup_regions = ", ".join([next(c['name'] for c in COUNTRIES if c['code'] == r) for r in regions])
    send_notification(
        f"Bot started\n"
        f"Keywords: {startup_kw}\n"
        f"Min RAM: {args.minram}GB\n"
        f"Regions: {startup_regions}\n"
        f"Check: every {args.interval}min | Heartbeat: every {args.heartbeat}hr"
        + (f" | Summary: every {args.summary}hr" if args.summary else "")
    )

    try:
        while True:
            all_results = []

            for region in regions:
                country = next(c for c in COUNTRIES if c['code'] == region)
                url = f"https://www.apple.com{country['url_path']}/shop/refurbished/mac/mac-studio"
                log(f"Checking {country['name']} ({region})...")
                try:
                    content = fetch_page(url)
                    if content:
                        page_text = content.lower()
                        matched_keywords = [kw for kw in args.keywords if kw.lower() in page_text]

                        if matched_keywords:
                            keyword_results = []

                            for kw in matched_keywords:
                                kw_name = "Mac Studio" if kw == "studio" else "MacBook Pro"
                                log(f"  Keyword '{kw}' ({kw_name}) found on {country['name']}.")
                                all_products = get_products_with_ram(content, 0, keyword_filter=kw)
                                high_ram_products = get_products_with_ram(content, args.minram, keyword_filter=kw)

                                def format_products(prods):
                                    lines = []
                                    for p in (prods or [])[:10]:
                                        chip_info = f" {p.get('chip', '')}" if p.get('chip') else ''
                                        screen_info = f" {p.get('screen', '')}" if p.get('screen') else ''
                                        lines.append(f"      - {p['model']}:{chip_info}{screen_info} {p['ram']} RAM, {p['capacity']} SSD, {p.get('price', 'N/A')}")
                                    return lines

                                if kw == 'studio':
                                    log(f"    Products total: {len(all_products) if all_products else 0}")
                                    for line in format_products(all_products):
                                        log(line)
                                    log(f"    Products with >= {args.minram}GB RAM: {len(high_ram_products) if high_ram_products else 0}")
                                    for line in format_products(high_ram_products):
                                        log(line)
                                else:
                                    log(f"    Products total: {len(all_products) if all_products else 0}")
                                    log(f"    Products with >= {args.minram}GB RAM: {len(high_ram_products) if high_ram_products else 0}")
                                    for line in format_products(high_ram_products):
                                        log(line)

                                keyword_results.append({
                                    'keyword': kw,
                                    'keyword_name': kw_name,
                                    'products': all_products,
                                    'high_ram_products': high_ram_products
                                })

                            all_results.append({
                                'region': region,
                                'country': country['name'],
                                'url': url,
                                'keyword_results': keyword_results
                            })
                        else:
                            log(f"No keywords {args.keywords} found on {country['name']}.")
                            all_results.append({
                                'region': region,
                                'country': country['name'],
                                'url': url,
                                'keyword_results': []
                            })
                    else:
                        log(f"Failed to fetch content for {country['name']}.")
                except requests.exceptions.Timeout:
                    log(f"Request timed out for {country['name']}")
                    all_results.append({'region': region, 'country': country['name'], 'error': 'timeout'})
                except Exception as e:
                    log(f"Error occurred for {country['name']}: {e}")
                    all_results.append({'region': region, 'country': country['name'], 'error': str(e)})

            # Accumulate results and increment cycle count
            cycle_count += 1
            has_high_ram_products = False

            for r in all_results:
                for kr in r.get('keyword_results', []):
                    high_ram_count = len(kr.get('high_ram_products') or [])
                    if high_ram_count > 0:
                        has_high_ram_products = True
                        kw = kr['keyword']
                        summary_counts[kw] = summary_counts.get(kw, 0) + high_ram_count

            # Send notification ONLY when high RAM products are found
            if all_results and has_high_ram_products:
                notification_lines = []
                for r in all_results:
                    if 'error' in r:
                        notification_lines.append(f"[{r['country']}] {r['error'].upper()}")
                    elif r.get('keyword_results'):
                        for kr in r['keyword_results']:
                            high_ram_count = len(kr.get('high_ram_products') or [])
                            if high_ram_count > 0:
                                product_lines = []
                                for p in (kr.get('high_ram_products') or [])[:10]:
                                    chip_info = f" {p.get('chip', '')}" if p.get('chip') else ''
                                    screen_info = f" {p.get('screen', '')}" if p.get('screen') else ''
                                    product_lines.append(f"  - {p['model']}:{chip_info}{screen_info} {p['ram']} RAM, {p['capacity']} SSD, {p.get('price', 'N/A')}")
                                notification_lines.append(f"[{r['country']}] {kr['keyword_name']}: {high_ram_count} products (>= {args.minram}GB RAM)\n" + "\n".join(product_lines))

                msg = f"GO GO GO!!!! Found high RAM products!\n\n" + "\n\n".join(notification_lines)
                send_notification(msg)
            elif not all_results:
                log("No results for any region.")

            # Send summary if enabled and interval elapsed
            if summary_sec and (time.time() - last_summary_time) >= summary_sec:
                summary_parts = []
                for kw in args.keywords:
                    count = summary_counts.get(kw, 0)
                    if count > 0:
                        kw_name = "Mac Studio" if kw == "studio" else "MacBook Pro"
                        summary_parts.append(f"{count} {kw_name} >= {args.minram}GB")

                if summary_parts:
                    product_summary = ", ".join(summary_parts)
                    msg = f"Summary - Bot checked {cycle_count} times across {len(regions)} regions\n{cycle_count} cycles found products: {product_summary}\nLast check: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
                else:
                    msg = f"Summary - Bot checked {cycle_count} times across {len(regions)} regions\nNo products found matching criteria\nLast check: {datetime.now().strftime('%Y-%m-%d %H:%M')}"

                send_notification(msg)
                last_summary_time = time.time()
                cycle_count = 0
                summary_counts = {kw: 0 for kw in args.keywords}

            time.sleep(interval_sec)
    except KeyboardInterrupt:
        log("Bot stopped.")
if __name__ == "__main__":
    main()