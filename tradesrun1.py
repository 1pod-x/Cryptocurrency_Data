import websocket
import json
import threading
import ssl
import pytz
import mysql.connector
from datetime import datetime
from threading import Lock
import signal
import sys
import logging

# Database Configuration
DB_CONFIG = {
    "host": "localhost",
    "user": "OneRoad",
    "password": "OneRoad",
    "database": "OneRoaddb"
}

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger()

chinatimezone = pytz.timezone("Asia/Macau")

Coinbase = 'Coinbase'
Binance = 'Binance'
OKX = 'OKX'
Bitfinex = 'Bitfinex'

coinbase_urls = "wss://ws-feed.exchange.coinbase.com"
binance_urls = []
bitfinex_urls = "wss://api.bitfinex.com/ws/2"
okx_urls = "wss://ws.okx.com:8443/ws/v5/public"

coins = ['btc', 'eth', 'ada', 'ltc', 'sol', 'doge', 'wbtc', 'weth']
for coin in coins:
    binance_urls.append(f"wss://stream.binance.com:9443/ws/{coin}usdt@trade")

bitfinexlpairs = {}
lock = Lock() 


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

# Signal handling for graceful shutdown
def signal_handler(sig, frame):
    logger.info("Shutting down...")
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)

# Message handlers for each exchange
def on_message_coinbase(ws, message):
    try:
        data = json.loads(message)
        if data.get('type') == 'match':
            coinbase_tradeid = data['trade_id']
            coinbase_symbol = data['product_id']
            coinbase_side = data['side']
            coinbase_size = data['size']
            coinbase_price = data['price']
            t00 = data['time']
            utctime = datetime.strptime(t00, '%Y-%m-%dT%H:%M:%S.%fZ')
            chinatime = utctime.replace(tzinfo=pytz.utc).astimezone(chinatimezone)
            coinbase_time = chinatime.strftime('%Y-%m-%d %H:%M:%S')

            conn = get_db_connection()
            cursor = conn.cursor()
            sql = 'INSERT INTO Trades (Trade_id, Exchange, Coin_Symbol, Side, Size, Price, Time) VALUES (%s, %s, %s, %s, %s, %s, %s)'
            variable = (coinbase_tradeid, Coinbase, coinbase_symbol, coinbase_side, coinbase_size, coinbase_price, coinbase_time)
            cursor.execute(sql, variable)
            conn.commit()
            cursor.close()
            conn.close()
    except Exception as e:
        logger.error(f"Coinbase Error: {e}")

def on_message_binance(ws, message):
    try:
        data = json.loads(message)
        binance_symbol = data['s']
        binance_price = data['p']
        binance_q = data['q']
        binance_time0 = data['T']
        binance_id = data['t']
        is_Buyer_Maker = data['m']
        binance_time = datetime.fromtimestamp(binance_time0 / 1000, pytz.utc).astimezone(chinatimezone).strftime('%Y-%m-%d %H:%M:%S')

        conn = get_db_connection()
        cursor = conn.cursor()
        sql = 'INSERT INTO Trades (Trade_id, Exchange, Coin_Symbol, is_Buyer_Maker, Size, Price, Time) VALUES (%s, %s, %s, %s, %s, %s, %s)'
        variable = (binance_id, Binance, binance_symbol, is_Buyer_Maker, binance_q, binance_price, binance_time)
        cursor.execute(sql, variable)
        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        logger.error(f"Binance Error: {e}")

def on_message_bitfinex(ws, message):
        data = json.loads(message)
        print(data[1])
        if data[1] == 'tu':  # Only process trade updates
            with lock:
                bitfinex_symbol = bitfinexlpairs.get(ws)
            bitfinex_id = data[2][0]
            bitfinex_time0 = data[2][1]
            bitfinex_time1=float(bitfinex_time0)
            bitfinex_time = datetime.fromtimestamp(bitfinex_time1 / 1000, pytz.utc).astimezone(chinatimezone).strftime('%Y-%m-%d %H:%M:%S')
            bitfinex_amount = abs(data[2][2])
            bitfinex_side = 'Buy' if data[2][2] > 0 else 'Sell'
            bitfinex_price = data[2][3]
            conn = get_db_connection()
            cursor = conn.cursor()
            sql = 'INSERT INTO Trades (Trade_id, Exchange, Coin_Symbol, Side, Size, Price, Time) VALUES (%s, %s, %s, %s, %s, %s, %s)'
            variable = (bitfinex_id, Bitfinex, bitfinex_symbol, bitfinex_side, bitfinex_amount, bitfinex_price, bitfinex_time)
            cursor.execute(sql, variable)
            conn.commit()
            cursor.close()
            conn.close()


def on_message_okx(ws, message):
    try:
        data = json.loads(message)
        okx_symbol = data['data'][0]['instId']
        okx_id = data['data'][0]['tradeId']
        okx_price = data['data'][0]['px']
        okx_size = data['data'][0]['sz']
        okx_side = data['data'][0]['side']
        okx_time0 = data['data'][0]['ts']
        okx_time1 = float(okx_time0)
        okx_time = datetime.fromtimestamp(okx_time1 / 1000, pytz.utc).astimezone(chinatimezone).strftime('%Y-%m-%d %H:%M:%S')

        conn = get_db_connection()
        cursor = conn.cursor()
        sql = 'INSERT INTO Trades (Trade_id, Exchange, Coin_Symbol, Side, Size, Price, Time) VALUES (%s, %s, %s, %s, %s, %s, %s)'
        variable = (okx_id, OKX, okx_symbol, okx_side, okx_size, okx_price, okx_time)
        cursor.execute(sql, variable)
        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        logger.error(f"OKX Error: {e}")

# Open handlers for each exchange
def on_open_coinbase(ws, trading_pair):
    subscribe_message = {
        "type": "subscribe",
        "channels": [{"name": "matches", "product_ids": [trading_pair]}]
    }
    ws.send(json.dumps(subscribe_message))
    logger.info(f"Subscribed to Coinbase {trading_pair}")

def on_open_binance(ws):
    logger.info("Subscribed to Binance stream.")

def on_open_bitfinex(ws, trading_pair):
    subscribe_message = {
        "event": "subscribe",
        "channel": "trades",
        "symbol": trading_pair
    }
    #with lock:
        #bitfinexlpairs[ws] = trading_pair
    ws.send(json.dumps(subscribe_message))
    logger.info(f"Subscribed to Bitfinex {trading_pair}")

def on_open_okx(ws, trading_pair):
    subscribe_message = {
        "op": "subscribe",
        "args": [{"channel": "trades", "instId": trading_pair}]
    }
    ws.send(json.dumps(subscribe_message))
    logger.info(f"Subscribed to OKX {trading_pair}")

# WebSocket connection starters
def start_coinbase_ws(trading_pair):
    ws = websocket.WebSocketApp(
        coinbase_urls,
        on_message=on_message_coinbase,
        on_open=lambda ws: on_open_coinbase(ws, trading_pair)
    )
    ws.run_forever(sslopt={"cert_reqs": ssl.CERT_NONE})

def start_binance_ws(url):
    ws = websocket.WebSocketApp(
        url,
        on_message=on_message_binance,
        on_open=on_open_binance
    )
    ws.run_forever(sslopt={"cert_reqs": ssl.CERT_NONE})

def start_bitfinex_ws(trading_pair):
    ws = websocket.WebSocketApp(
        bitfinex_urls,
        on_message=on_message_bitfinex,
        on_open=lambda ws: on_open_bitfinex(ws, trading_pair)
    )
    ws.run_forever(sslopt={"cert_reqs": ssl.CERT_NONE})

def start_okx_ws(trading_pair):
    ws = websocket.WebSocketApp(
        okx_urls,
        on_message=on_message_okx,
        on_open=lambda ws: on_open_okx(ws, trading_pair)
    )
    ws.run_forever(sslopt={"cert_reqs": ssl.CERT_NONE})

# Starting threads for WebSocket connections
if __name__ == "__main__":
    coinbase_pairs = ['BTC-USD', 'ETH-USD']
    bitfinex_pairs = ['tBTCUSD', 'tETHUSD']
    okx_pairs = ['BTC-USDT', 'ETH-USDT']

    # Coinbase
    for pair in coinbase_pairs:
        threading.Thread(target=start_coinbase_ws, args=(pair,)).start()

    # Binance
    for url in binance_urls:
        threading.Thread(target=start_binance_ws, args=(url,)).start()

    # Bitfinex
    for pair in bitfinex_pairs:
        threading.Thread(target=start_bitfinex_ws, args=(pair,)).start()

    # OKX
    for pair in okx_pairs:
        threading.Thread(target=start_okx_ws, args=(pair,)).start()