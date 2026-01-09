#!/usr/bin/env python3
"""
Crypto Ticker for 64x32 RGB Matrix
Displays BTC, ETH, and SOL prices with cycling display
"""

import time
import json
import ssl
import gc
import urllib.request
from rgbmatrix import RGBMatrix, RGBMatrixOptions, graphics

# Configuration
COINS = [
    {"id": "bitcoin", "symbol": "BTC"},
    {"id": "ethereum", "symbol": "ETH"},
    {"id": "solana", "symbol": "SOL"},
]
UPDATE_INTERVAL = 30  # seconds
DISPLAY_TIME = 7  # seconds per coin
API_URL = "https://api.coingecko.com/api/v3/simple/price"

# Colors (RGB)
COLOR_SYMBOL = (255, 255, 0)      # Yellow
COLOR_POSITIVE = (0, 255, 0)      # Green
COLOR_NEGATIVE = (255, 0, 0)      # Red
COLOR_PRICE = (255, 191, 0)       # Amber

# Font path
FONT_PATH = "/home/pi/crypto-ticker/"


def setup_matrix():
    """Configure the RGB matrix for Adafruit Bonnet."""
    options = RGBMatrixOptions()
    options.rows = 32
    options.cols = 64
    options.chain_length = 1
    options.parallel = 1
    options.hardware_mapping = 'adafruit-hat'
    options.gpio_slowdown = 4
    options.brightness = 80
    options.disable_hardware_pulsing = True
    options.drop_privileges = False
    options.pwm_dither_bits = 0
    return RGBMatrix(options=options)


def format_price(price):
    """Format price with commas, handling 6+ digit prices."""
    if price >= 100000:
        return "${:,.0f}".format(price)
    elif price >= 10000:
        return "${:,.0f}".format(price)
    elif price >= 1000:
        return "${:,.2f}".format(price)
    elif price >= 100:
        return "${:.2f}".format(price)
    elif price >= 1:
        return "${:.2f}".format(price)
    else:
        return "${:.4f}".format(price)


def format_percent(change):
    """Format percentage change."""
    if change >= 0:
        return "+{:.1f}%".format(change)
    else:
        return "{:.1f}%".format(change)


def fetch_prices():
    """Fetch current prices from CoinGecko API using urllib."""
    try:
        ids = ",".join([coin["id"] for coin in COINS])
        url = f"{API_URL}?ids={ids}&vs_currencies=usd&include_24hr_change=true"

        # Create SSL context that works better on Pi
        ctx = ssl.create_default_context()

        req = urllib.request.Request(
            url,
            headers={'User-Agent': 'CryptoTicker/1.0'}
        )

        with urllib.request.urlopen(req, timeout=15, context=ctx) as response:
            data = json.loads(response.read().decode('utf-8'))

        prices = {}
        for coin in COINS:
            coin_data = data.get(coin["id"], {})
            prices[coin["symbol"]] = {
                "price": coin_data.get("usd", 0),
                "change": coin_data.get("usd_24h_change", 0)
            }
        return prices
    except Exception as e:
        print(f"Error fetching prices: {e}")
        return None


def draw_ticker(matrix, canvas, font_symbol, font_price, symbol, price, change):
    """Draw the ticker display for one coin."""
    # Clear with explicit fill to avoid ghosting
    canvas.Fill(0, 0, 0)

    # Symbol color (yellow)
    color_sym = graphics.Color(*COLOR_SYMBOL)

    # Percent change color (green/red)
    if change >= 0:
        color_pct = graphics.Color(*COLOR_POSITIVE)
    else:
        color_pct = graphics.Color(*COLOR_NEGATIVE)

    # Price color (amber)
    color_price = graphics.Color(*COLOR_PRICE)

    # Format strings
    price_str = format_price(price)
    pct_str = format_percent(change)

    # Draw symbol (top left)
    graphics.DrawText(canvas, font_symbol, 1, 12, color_sym, symbol)

    # Draw percent (top right)
    pct_width = sum([font_symbol.CharacterWidth(ord(c)) or 4 for c in pct_str])
    pct_x = 64 - pct_width - 1
    graphics.DrawText(canvas, font_symbol, pct_x, 12, color_pct, pct_str)

    # Draw price (bottom, right-aligned)
    price_width = sum([font_price.CharacterWidth(ord(c)) or 5 for c in price_str])
    price_x = 64 - price_width - 1
    graphics.DrawText(canvas, font_price, price_x, 30, color_price, price_str)

    return canvas


def main():
    """Main loop."""
    print("Starting Crypto Ticker...")

    # Load fonts BEFORE matrix initialization
    font_symbol = graphics.Font()
    font_price = graphics.Font()

    font_file_symbol = "/home/pi/rpi-rgb-led-matrix/fonts/6x12.bdf"
    font_file_price = "/home/pi/rpi-rgb-led-matrix/fonts/7x13.bdf"

    print(f"Loading font: {font_file_symbol}")
    font_symbol.LoadFont(font_file_symbol)
    print(f"Loading font: {font_file_price}")
    font_price.LoadFont(font_file_price)
    print("Fonts loaded successfully")

    # Now setup matrix
    matrix = setup_matrix()
    canvas = matrix.CreateFrameCanvas()
    print("Matrix initialized")

    # Initialize prices
    prices = None
    last_fetch = 0
    coin_index = 0
    last_switch = time.time()

    print("Ticker running. Press Ctrl+C to stop.")

    try:
        while True:
            current_time = time.time()

            # Fetch new prices every UPDATE_INTERVAL seconds
            if prices is None or (current_time - last_fetch) >= UPDATE_INTERVAL:
                new_prices = fetch_prices()
                if new_prices:
                    prices = new_prices
                    print(f"Prices updated: {prices}")
                last_fetch = current_time
                gc.collect()

            # Switch coins every DISPLAY_TIME seconds
            if (current_time - last_switch) >= DISPLAY_TIME:
                coin_index = (coin_index + 1) % len(COINS)
                last_switch = current_time

            # Draw current coin
            if prices:
                coin = COINS[coin_index]
                symbol = coin["symbol"]
                data = prices.get(symbol, {"price": 0, "change": 0})

                canvas = draw_ticker(
                    matrix, canvas,
                    font_symbol, font_price,
                    symbol,
                    data["price"],
                    data["change"]
                )
                canvas = matrix.SwapOnVSync(canvas)

            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        matrix.Clear()

if __name__ == "__main__":
    main()
