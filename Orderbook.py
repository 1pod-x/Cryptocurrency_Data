import requests
import time
from datetime import datetime
import pytz
import csv
import mysql
import mysql.connector
import websocket
mydb=mysql.connector.connect(host="localhost", user="OneRoad", password="OneRoad", database="OneRoaddb")
cursor=mydb.cursor(buffered=True)
coins=['BTC','ETH','ADA','LTC','SOL','DOGE','WBTC','WETH']
okxurl='https://www.okx.com'
bitfnexurl='https://api.bitfinex.com'
binanceurl='https://api.binance.com' 
coinbaseurl='https://api.exchange.coinbase.com'
chinatimezone=pytz.timezone("Asia/Macau")
Binance='Binance' 
OKX='OKX'
Coinbase='Coinbase'
Bitfinex='Bitfinex'
def orderbook():
   for x in coins:
    # get data of specific coins listed from api
    symbol=x+'/USDT'
    okxorderbook=requests.get(okxurl+'/api/v5/market/books?instId='+x+'-USD-SWAP&sz=3').json()
    binanceorderbook=requests.get(binanceurl+'/api/v3/depth?symbol='+x+'USDT&limit=3').json()
    coinbaseorderbook=requests.get(coinbaseurl+'/products/'+x+'-USDT/book').json()
    bitfnexorderbook=requests.get(bitfnexurl+'/v1/book/'+x+'USD?limit_asks=3&limit_bids=3').json()
    #check whether data of one coin exists
    
    if okxorderbook != {'code': '51001', 'msg': 'Instrument ID does not exist.'}: 
      okxorderbook_time1=okxorderbook['data'][0]['ts']
      t4=float(okxorderbook_time1)
      ts1=t4/1000
      okxorderbook_time1=datetime.fromtimestamp(ts1)
      okxorderbook_time=okxorderbook_time1.strftime('%Y-%m-%d %H:%M:%S')
      for e in okxorderbook['data'][0]['asks']:
        okxorderbook_askprice=e[0]
        okxorderbook_askamount=e[1]
      for r in okxorderbook['data'][0]['bids']:
        okxorderbook_bidprice=r[0]
        okxorderbook_bidamount=r[1]
      
      variable3=(symbol,OKX,okxorderbook_bidprice,okxorderbook_bidamount,okxorderbook_askprice,okxorderbook_askamount,okxorderbook_time)
      #variable3={'Symbol': okxorderbooksymbol,'Exchange': OKX,'Bid_Price': okxorderbook_bidprice,'Bid_Amount': okxorderbook_bidamount,'Ask_Price': okxorderbook_askprice,'Ask_Amount': okxorderbook_askamount,'Time':okxorderbook_time}
      sqlokx='INSERT INTO Order_Book (Symbol,Exchange,Bid_Price,Bid_Amount,Ask_Price,Ask_Amount,Time) VALUES(%s,%s,%s,%s,%s,%s,%s)'
      cursor.execute(sqlokx,variable3)
    if  binanceorderbook != {"code":-1121,"msg":"Invalid symbol."}:
       for j in binanceorderbook["bids"]:
        binance_bidsprice=j[0]
        binance_bidsamount=j[1]
       for l in binanceorderbook["asks"]:
        binance_asksprice=l[0]
        binance_asksamount=l[1]
       binance_time1=datetime.now()
       binance_time=binance_time1.strftime('%Y-%m-%d %H:%M:%S')
       sqlbin="INSERT INTO Order_Book (Symbol,Exchange,Bid_Price,Bid_Amount,Ask_Price,Ask_Amount,Time) VALUES(%s,%s,%s,%s,%s,%s,%s)"
       variable4=(symbol,Binance,binance_bidsprice,binance_bidsamount,binance_asksprice,binance_asksamount,binance_time)
       #variable4={'Symbol': binance_symbol,'Exchange': Binance,'Bid_Price': binance_bidsprice,'Bid_Amount': binance_bidsamount,'Ask_Price': binance_asksprice,'Ask_Amount': binance_asksamount,'Time': binance_time}
       cursor.execute(sqlbin,variable4)
    if coinbaseorderbook != {'message': 'NotFound'} :
       #process data got from api
       coinbaseorderbook_bidprice=coinbaseorderbook['bids'][0][0]
       coinbaseorderbook_bidamount=coinbaseorderbook['bids'][0][1]
       coinbaseorderbook_askprice=coinbaseorderbook['asks'][0][0]
       coinbaseorderbook_askamount=coinbaseorderbook['asks'][0][1]
       #change timezone and time format
       t00=coinbaseorderbook['time']
       utctime=datetime.strptime(t00,'%Y-%m-%dT%H:%M:%S.%fz')
       chinatime=utctime.replace(tzinfo=pytz.utc).astimezone(chinatimezone)
       coinbaseorderbook_time=chinatime.strftime('%Y-%m-%d %H:%M:%S')
       #store values to variable2 and insert them to database
       variable2=(symbol,Coinbase,coinbaseorderbook_bidprice,coinbaseorderbook_bidamount,coinbaseorderbook_askprice,coinbaseorderbook_askamount,coinbaseorderbook_time)
       #variable2={'Symbol':coinbaseorderbooksymbol,'Exchange': Coinbase,'Bid_Price': coinbaseorderbook_bidprice,'Bid_Amount': coinbaseorderbook_bidamount,'Ask_Price': coinbaseorderbook_askprice,'Ask_Amount': coinbaseorderbook_askamount,'Time': coinbaseorderbook_time}
       sqlcoin='INSERT INTO Order_Book (Symbol,Exchange,Bid_Price,Bid_Amount,Ask_Price,Ask_Amount,Time) VALUES(%s,%s,%s,%s,%s,%s,%s)'
       cursor.execute(sqlcoin,variable2)
    if bitfnexorderbook != {'message': 'Unknown symbol'}:
       #process bid data got from api
       for i in bitfnexorderbook['bids']:
        bitfnexorderbookbid_price=i['price']
        bitfnexorderbookbid_amount=i['amount']
        bitfnexorderbookbid_timestamp=i['timestamp']
        tf=float(bitfnexorderbookbid_timestamp)
        bitfnexorderbookbid_time=datetime.fromtimestamp(tf)
       #process ask data got from api
       for s in bitfnexorderbook['asks']:
        bitfnexorderbookask_price=s['price']
        bitfnexorderbookask_amount=s['amount']
       #insert data to database
       sqlbit='INSERT INTO Order_Book (Symbol,Exchange,Bid_Price,Bid_Amount,Ask_Price,Ask_Amount,Time) VALUES(%s,%s,%s,%s,%s,%s,%s)'
       #variable1={'Symbol': bitfnexorderbook_symbol,'Exchange': Bitfinex,'Bid_Price': bitfnexorderbookbid_price,'Bid_Amount':bitfnexorderbookbid_amount,'Ask_Price':bitfnexorderbookask_price,'Ask_Amount': bitfnexorderbookask_amount,'Time':bitfnexorderbookbid_time}
       variable1=(symbol,Bitfinex,bitfnexorderbookbid_price,bitfnexorderbookbid_amount,bitfnexorderbookask_price,bitfnexorderbookask_amount,bitfnexorderbookbid_time)
       cursor.execute(sqlbit,variable1)
    mydb.commit()
   variable=[variable1,variable2,variable3,variable4]
while True:
  orderbook()
  time.sleep(1)
  

       
          
    
  




