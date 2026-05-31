# Mac Refurbished Bot

Monitor Apple refurbished store for Mac Studio and MacBook Pro with custom RAM thresholds.

## Features

- Monitor multiple Apple store regions (Germany, France, Netherlands, Italy, Switzerland, Spain, US)
- Support for Mac Studio and MacBook Pro detection
- Filter by minimum RAM (e.g., 64GB+)
- Push notifications via ntfy.sh (only when matching products are found)
- Startup notification with bot configuration
- Periodic summary notifications with product counts
- Heartbeat notifications to confirm bot is running
- Logging support
- Configurable check, heartbeat, and summary intervals

## Installation

```bash
git clone https://github.com/xFengleN/MacRefurbBot.git
cd MacRefurbBot

# Create virtual environment (optional but recommended)
python -m venv .myenv
source .myenv/bin/activate  # On macOS/Linux
# .myenv\Scripts\activate   # On Windows

# Install dependencies
pip install requests beautifulsoup4
```

## Usage

```bash
# Default: Germany, Mac Studio, 64GB min, 30min check interval, 1hr heartbeat
python macs_refurb_bot.py

# Search for Mac Studio only
python macs_refurb_bot.py -k studio

# Search for MacBook Pro only
python macs_refurb_bot.py -k macbook-pro

# Search both Mac Studio and MacBook Pro
python macs_refurb_bot.py -k studio macbook-pro

# Check multiple regions
python macs_refurb_bot.py -r de fr nl

# Check all regions
python macs_refurb_bot.py -r all

# Custom minimum RAM (e.g., 32GB)
python macs_refurb_bot.py -m 32

# Enable logging to ./logs folder
python macs_refurb_bot.py -l

# Summary every 6 hours
python macs_refurb_bot.py -sum 6

# Heartbeat every 2 hours, summary every 12 hours
python macs_refurb_bot.py -b 2 -sum 12

# Full example: all regions, 10min check interval, 2hr heartbeat, 6hr summary, logging enabled
python macs_refurb_bot.py -r all -i 10 -b 2 -sum 6 -l
```

## Command Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `-i, --interval` | Check interval in minutes | 30 |
| `-b, --heartbeat` | Heartbeat interval in hours | 1 |
| `-sum, --summary` | Send summary notification every x hours | Disabled |
| `-l, --log` | Enable logging to ./logs folder | Disabled |
| `-d, --logdir` | Log directory | ./logs |
| `-r, --regions` | Regions to check (e.g., -r de fr or -r all) | de |
| `-m, --minram` | Minimum RAM in GB to notify | 64 |
| `-k, --keywords` | Keywords to search: studio, macbook-pro | studio |

## Available Regions

- `de` - Germany
- `fr` - France
- `nl` - Netherlands
- `it` - Italy
- `ch-de` - Switzerland
- `es` - Spain
- `us` - United States

## Notification

The bot sends push notifications via [ntfy.sh](https://ntfy.sh). To receive notifications:

1. Install the ntfy app on your phone
2. Subscribe to topic: `g_mac_bot`

Or customize the `send_notification` function in `macs_refurb_bot.py` to use your own ntfy topic or notification method.

## How It Works

1. Sends a startup notification with bot configuration (keywords, RAM threshold, regions, intervals)
2. Fetches the Apple refurbished store page for the specified region
3. Checks if the specified keyword(s) exist in the page
4. Parses the product data from `REFURB_GRID_BOOTSTRAP` JavaScript variable
5. Filters products by minimum RAM requirement
6. Sends push notification only when products matching criteria are found
7. Optionally sends periodic summary notifications with aggregated product counts

## Testing

Run the included test suite:

```bash
source .myenv/bin/activate
python test_macs_refurb_bot.py
```

The test suite includes 22 tests covering:
- Constants and configuration validation
- Product extraction from HTML
- RAM filtering logic
- Keyword matching
- Price extraction (EUR/USD)
- Product field validation
- HTTP fetch handling

## License

MIT