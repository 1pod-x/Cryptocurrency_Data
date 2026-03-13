import websocket
import json
import threading
import ssl
import pytz
from datetime import datetime
coinbase_urls = "wss://ws-feed.exchange.coinbase.com"
binance_urls = []
bitfinex_urls = "wss://api.bitfinex.com/ws/2"
okx_urls = "wss://real.okex.com:8443/ws/v3"
coins = ['btc', 'eth', 'ada', 'ltc', 'sol', 'doge', 'wbtc', 'weth']
for i in coins:
    binance_urls.append(f"wss://stream.binance.com:9443/ws/{i}usdt@trade")
def on_message_coinbase(ws, message):
    data = json.loads(message)
    if data.get('type') == 'match':
        coinbase_tradeid = data['trade_id']
        coinbase_symbol=data['product_id']
        coinbase_side=data['side']
        coinbase_size = data['size']
        coinbase_price = data['price']
        t00 = data['time']
        utctime = datetime.strptime(t00, '%Y-%m-%dT%H:%M:%S.%fz')
        chinatime = utctime.replace(tzinfo=pytz.utc).astimezone(chinatimezone)
        coinbase_time = chinatime.strftime('%Y-%m-%d %H:%M:%S')
        #print(f"Coinbase {data}")

# Function to handle messages from Binance WebSocket
def on_message_binance(ws, message):
    data = json.loads(message)
    print(f"Binance Trade: {data}")
    
# Function to handle messages from Bitfinex WebSocket
def on_message_bitfinex(ws, message):
    data = json.loads(message)
    #print(f"Bitfinex Trade: {data}")

# Function to handle messages from OKX WebSocket
def on_message_okx(ws, message):
    data = json.loads(message)
    #print(f"OKX Trade: {data}")

# Open connection for Coinbase WebSocket
def on_open_coinbase(ws, trading_pair):
    subscribe_message = {
        "type": "subscribe",
        "channels": [{"name": "matches", "product_ids": [trading_pair]}]
    }

    ws.send(json.dumps(subscribe_message))
    print(f"Subscribed to Coinbase trade for {trading_pair}")
# Open connection for Binance WebSocket
def on_open_binance(ws, trading_pair):
    print(f"Subscribed to Binance trade for {trading_pair}")

# Open connection for Bitfinex WebSocket
def on_open_bitfinex(ws, trading_pair):
    subscribe_message = {
        "event": "subscribe",
        "channel": "trades",
        "symbol": trading_pair
    }
    ws.send(json.dumps(subscribe_message))

# Open connection for OKX WebSocket
def on_open_okx(ws, trading_pair):
    subscribe_message = {
        "op": "subscribe",
        "args": [{"channel": "spot/trade", "instId": trading_pair}]
    }
    ws.send(json.dumps(subscribe_message))

# Start WebSocket connection for Coinbase
def start_coinbase_ws(trading_pair):
    ws = websocket.WebSocketApp(coinbase_urls, 
                                on_message=on_message_coinbase, 
                                on_open=lambda ws: on_open_coinbase(ws, trading_pair))
    ws.run_forever(sslopt={"cert_reqs": ssl.CERT_NONE})

# Start WebSocket connection for Binance
def start_binance_ws(trading_pair):
    binance_url = f"wss://stream.binance.com:9443/ws/{trading_pair}@trade"
    ws = websocket.WebSocketApp(binance_url, 
                                on_message=on_message_binance, 
                                on_open=lambda ws: on_open_binance(ws, trading_pair))
    ws.run_forever(sslopt={"cert_reqs": ssl.CERT_NONE})

# Start WebSocket connection for Bitfinex
def start_bitfinex_ws(trading_pair):
    ws = websocket.WebSocketApp(bitfinex_urls, 
                                on_message=on_message_bitfinex, 
                                on_open=lambda ws: on_open_bitfinex(ws, trading_pair))
    ws.run_forever(sslopt={"cert_reqs": ssl.CERT_NONE})

# Start WebSocket connection for OKX
def start_okx_ws(trading_pair):
    ws = websocket.WebSocketApp(okx_urls, 
                                on_message=on_message_okx, 
                                on_open=lambda ws: on_open_okx(ws, trading_pair))
    ws.run_forever(sslopt={"cert_reqs": ssl.CERT_NONE})

# Start all WebSocket connections concurrently using threads for each pair
def start_all():
    threads = []
    
    # Coinbase threads for each pair
    coinbase_pairs = ['BTC-USDT', 'ETH-USDT', 'ADA-USDT', 'SOL-USDT', 'DOGE-USDT', 'WBTC-USDT', 'LTC-USDT', 'WETH-USDT']
    for pair in coinbase_pairs:
        thread_coinbase = threading.Thread(target=start_coinbase_ws, args=(pair,))
        threads.append(thread_coinbase)
    
    # Binance threads for each pair
    binancepiars=[]
    for coin in coins:
        binancepiars.append(f"{coin}usdt") 
        for binance_pair in binancepiars:
         thread_binance = threading.Thread(target=start_binance_ws, args=(binance_pair,))
         threads.append(thread_binance)
    
    # Bitfinex threads for each pair
    bitfinex_pairs = ['tBTCUSD', 'tETHUSD', 'tADAUSD', 'tSOLUSD', 'tDOGEUSD', 'tWBTCUSD', 'tLTCUSD', 'tWETH-USD']
    '''for pair in bitfinex_pairs:
        thread_bitfinex = threading.Thread(target=start_bitfinex_ws, args=(pair,))
        threads.append(thread_bitfinex)'''

    # OKX threads for each pair
    okx_pairs = ['BTC-USDT', 'ETH-USDT', 'ADA-USDT', 'SOL-USDT', 'DOGE-USDT', 'WBTC-USDT', 'LTC-USDT', 'WETH-USDT']
    for pair in okx_pairs:
        thread_okx = threading.Thread(target=start_okx_ws, args=(pair,))
        threads.append(thread_okx)

    # Start all threads
    for thread in threads:
        thread.start()
    
    # Join all threads to wait for completion
    for thread in threads:
        thread.join()

if __name__ == "__main__":
    start_all()
