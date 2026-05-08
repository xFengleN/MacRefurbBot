import time
import requests
from bs4 import BeautifulSoup
import argparse
import os
import logging
from datetime import datetime
import re
import json

# Configuration
COUNTRIES = [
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

DEFAULT_CHECK_INTERVAL = 1800
DEFAULT_HEARTBEAT_INTERVAL = 3600
DEFAULT_LOG_DIR = "./logs"

logger = logging.getLogger(__name__)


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


def get_products_with_ram(content, min_ram_gb=64):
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
    for tile in data.get('tiles', []):
        dims = tile.get('filters', {}).get('dimensions', {})
        model = dims.get('refurbClearModel', '')
        ram = dims.get('tsMemorySize', '')
        capacity = dims.get('dimensionCapacity', '')
        year = dims.get('dimensionRelYear', '')
        title = tile.get('title', '')[:50]

        ram_gb = parse_ram(ram)
        if ram_gb >= min_ram_gb:
            specs.append({'model': model, 'ram': ram, 'capacity': capacity, 'year': year, 'title': title})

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
    parser = argparse.ArgumentParser(description='Mac Refurbished Bot')
    parser.add_argument('-i', '--interval', type=int, default=DEFAULT_CHECK_INTERVAL,
                        help=f'Check interval in seconds (default: {DEFAULT_CHECK_INTERVAL})')
    parser.add_argument('-b', '--heartbeat', type=int, default=DEFAULT_HEARTBEAT_INTERVAL,
                        help=f'Heartbeat interval in seconds (default: {DEFAULT_HEARTBEAT_INTERVAL})')
    parser.add_argument('-l', '--log', action='store_true',
                        help='Enable logging to ./logs folder')
    parser.add_argument('-d', '--logdir', type=str, default=DEFAULT_LOG_DIR,
                        help=f'Log directory (default: {DEFAULT_LOG_DIR})')
    parser.add_argument('-r', '--regions', nargs='+', default=[DEFAULT_COUNTRY],
                        help=f'Regions to check (e.g., -r de fr or -r all). Available: {", ".join(c["code"] for c in COUNTRIES)}')
    parser.add_argument('-m', '--minram', type=int, default=64,
                        help='Minimum RAM in GB to notify (default: 64)')
    args = parser.parse_args()

    if 'all' in args.regions:
        regions = [c['code'] for c in COUNTRIES]
    else:
        regions = [r for r in args.regions if any(c['code'] == r for c in COUNTRIES)]
    if not regions:
        regions = [DEFAULT_COUNTRY]

    setup_logging(args.log, args.logdir)
    log(f"Bot is starting... (check interval: {args.interval}s, heartbeat: {args.heartbeat}s, regions: {regions})")

    last_heartbeat = time.time()

    try:
        while True:
            for region in regions:
                country = next(c for c in COUNTRIES if c['code'] == region)
                url = f"https://www.apple.com{country['url_path']}/shop/refurbished/mac/mac-studio"
                log(f"Checking {country['name']} ({region})...")
                try:
                    content = fetch_page(url)
                    if content and parse_content(content, KEYWORD):
                        log(f"Keyword '{KEYWORD}' found on {country['name']}.")
                        products = get_products_with_ram(content, args.minram)
                        msg = f"HEY!!!!!! GO GO GO!!!! Keyword '{KEYWORD}' found on {country['name']}!!!\n\n{url}"
                        if products:
                            spec_lines = "\n".join([f"  - {p['model']}: {p['ram']} RAM, {p['capacity']} SSD" for p in products[:5]])
                            msg += f"\n\nProducts with >= {args.minram}GB RAM:\n{spec_lines}"
                        else:
                            msg += f"\n\nNo products with >= {args.minram}GB RAM found."
                        send_notification(msg)
                    else:
                        log(f"Keyword '{KEYWORD}' NOT found on {country['name']}.")
                except requests.exceptions.Timeout:
                    log(f"Request timed out for {country['name']}")
                    send_notification(f"Timeout for {country['name']} ({region})")
                except Exception as e:
                    log(f"Error occurred for {country['name']}: {e}")
                    send_notification(f"Error for {country['name']}: {e}")

            now = time.time()
            if now - last_heartbeat >= args.heartbeat:
                send_notification(f"Heartbeat - Bot is alive (checked {regions} every {args.interval}s)")
                last_heartbeat = now

            time.sleep(args.interval)
    except KeyboardInterrupt:
        log("Bot stopped.")
if __name__ == "__main__":
    main()