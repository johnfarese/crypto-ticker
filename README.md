# Crypto Ticker for Raspberry Pi RGB Matrix

Displays BTC, ETH, and SOL prices on a 64x32 RGB LED matrix using an Adafruit RGB Matrix Bonnet.

## Display Layout

```
┌────────────────────────────────────┐
│ BTC                      +2.3%    │
│                                    │
│                       $102,345    │
└────────────────────────────────────┘
```

- **Symbol** (top-left): Yellow
- **24h Change** (top-right): Green (+) / Red (-)
- **Price** (bottom-right): Amber

Cycles through BTC → ETH → SOL every 10 seconds. Prices update every 30 seconds.

## Setup Options

### Option A: Docker (Recommended)

Docker handles auto-restart on reboot.

```bash
# Install Docker (if not already installed)
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Log out and back in, then:
cd ~/crypto-ticker
docker-compose up -d --build
```

**Commands:**
```bash
docker-compose logs -f        # View logs
docker-compose restart        # Restart
docker-compose down           # Stop
docker-compose up -d          # Start
```

### Option B: Systemd Service (Alternative)

If Docker is too heavy for the Pi Zero, use systemd instead.

1. Create the service file:

```bash
sudo nano /etc/systemd/system/crypto-ticker.service
```

2. Add this content:

```ini
[Unit]
Description=Crypto Ticker
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=root
WorkingDirectory=/home/pi/crypto-ticker
ExecStart=/usr/bin/python3 /home/pi/crypto-ticker/ticker.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

3. Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable crypto-ticker
sudo systemctl start crypto-ticker
```

**Commands:**
```bash
sudo systemctl status crypto-ticker   # Check status
sudo journalctl -u crypto-ticker -f   # View logs
sudo systemctl restart crypto-ticker  # Restart
```

## Running Directly (Testing)

```bash
cd ~/crypto-ticker
pip install -r requirements.txt
sudo python3 ticker.py
```

Note: Must run as root (sudo) for GPIO access.

## Configuration

Edit `ticker.py` to customize:

```python
# Add/remove coins
COINS = [
    {"id": "bitcoin", "symbol": "BTC"},
    {"id": "ethereum", "symbol": "ETH"},
    {"id": "solana", "symbol": "SOL"},
]

# Timing
UPDATE_INTERVAL = 30  # API refresh (seconds)
DISPLAY_TIME = 10     # Time per coin (seconds)

# Colors (RGB tuples)
COLOR_SYMBOL = (255, 255, 0)      # Yellow
COLOR_POSITIVE = (0, 255, 0)      # Green
COLOR_NEGATIVE = (255, 0, 0)      # Red
COLOR_PRICE = (255, 191, 0)       # Amber
```

## Troubleshooting

**Display not working:**
- Ensure the bonnet is seated properly
- Check that you're running as root/privileged
- Try reducing `gpio_slowdown` in the code (try 2 or 3)

**Flickering:**
- Increase `gpio_slowdown` (try 5 or 6)
- The Pi Zero may need `disable_hardware_pulsing = True` (already set)

**Network errors:**
- The ticker continues displaying last known prices if API fails
- Check your Wi-Fi connection

**Memory issues:**
- The script runs `gc.collect()` after each API call
- If still having issues, increase `UPDATE_INTERVAL`

## API

Uses [CoinGecko](https://www.coingecko.com/en/api) free API (no key required).
Rate limit: ~10-30 calls/minute for free tier.
