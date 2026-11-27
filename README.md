# Cryptocurrency Liquidity Database — Design & Data

## Overview

This database is designed for business researchers to analyze cryptocurrency liquidity data. Liquidity measures the ease of exchanging a cryptocurrency without significantly impacting its price. The design collects trade data, order book data, blockchain TVL, cross-chain bridge TVL, kline data, and exchange trading volume.

## Data to Gather

*   **Trade data**: Used to analyze flowing price, trading volume over time, and, when aggressor/taker side is available, transaction direction.
*   **Bid/Ask price and Order Book**: Bid price is the price at which somebody is willing to buy; ask price is the price at which somebody wants to sell. A narrower bid-ask spread generally indicates higher liquidity, but spread alone is not sufficient; order book depth and price impact also matter. Order Book contains bid and ask orders and can be used to analyze cryptocurrency liquidity.
*   **Total Value Locked (TVL) of Blockchains**: Total value of assets locked in DeFi protocols on a blockchain. TVL is a proxy indicator for DeFi liquidity: more value locked may make assets easier to exchange on DeFi platforms, but TVL does not directly equal tradable depth.
*   **TVL of Cross-Chain Bridges**: A cross-chain bridge is a protocol used to transmit one asset from one blockchain to another. Bridge TVL is a key indicator of cross-chain bridge liquidity.
*   **Kline data**: Includes highest price, lowest price, open price, and close price. Kline data reflects price fluctuation and is an indirect indicator of liquidity; higher liquidity generally implies lower price impact for a given trade size, not necessarily lower price fluctuation in all cases.
*   **Total Trading Volume of Exchanges**: Shows the value being traded on an exchange. The higher the value, the more liquid the exchange generally is. The statistical window (e.g., 24h volume) should be documented.

For order book, trade, and kline data, we gathered 8 trade pairs:

`BTC/USDT`, `ETH/USDT`, `SOL/USDT`, `ADA/USDT`, `DOGE/USDT`, `WBTC/USDT`, `WETH/USDT`, `LTC/USDT`

from 4 exchanges:

`Binance`, `Coinbase`, `OKX`, `Bitfinex`

## Time Period of Data

| Data Type                         | Time Period                                         | Frequency / Notes                                                        |
| :-------------------------------- | :-------------------------------------------------- | :----------------------------------------------------------------------- |
| Trade                             | From `2024-11-16 03:26:43` to `2024-11-16 05:24:43` | Every transaction for the selected pairs and exchanges during the period |
| Order Book                        | From `2024-11-16 03:26:40` to `2024-11-16 05:09:19` | `1s`                                                                     |
| TVL of Blockchains                | At `2024/11/16 08:00`                               | Single snapshot                                                          |
| TVL of Cross-Chain Bridges        | At `2024/11/16 00:00`                               | Single snapshot                                                          |
| Kline Data                        | From `2024-11-14 16:00` to `2024-11-15 16:00`       | `1h / 1min / 1s`                                                         |
| Total Trading Volume of Exchanges | At `2024-11-07 12:39:34`                            | Single snapshot; the volume window must be specified                     |

## Data Extraction

### Order Book Data

We extracted Order Book data using Python from API.

1.  Define coins to collect.
2.  Define API location for acquiring data.
3.  Get data of every coin.
4.  Check if data of a coin exists.
5.  If it exists, manage data.
6.  Send it to our database.

### Trades Data

We extracted Trades data using WebSocket.

1.  Subscribe to **trade channels**.
2.  Manage data acquired.
3.  Start to acquire and process data.
4.  Make threads to ensure the process of acquiring from different WebSockets runs together.

## ERD Design

### Business Rules

*   A cryptocurrency may be deployed on one or more blockchains. In this project, we record the primary blockchain mapping for the collected assets; if multi-chain assets are to be fully modeled, add a `Cryptocurrency_Blockchain` associative entity.
*   A blockchain contains one or many cryptocurrencies.
*   A cross-chain bridge connects two or more blockchains.
*   A blockchain can participate in one or many cross-chain bridges.
*   An exchange lists one or many cryptocurrencies.
*   A cryptocurrency can be listed on many exchanges.
*   In this dataset, each base cryptocurrency is represented by one USDT pair symbol; however, the same pair symbol can be listed on multiple exchanges.
*   A USDT trade pair belongs to exactly one base cryptocurrency and is listed on one or more exchanges.
*   A trade pair on a specific exchange has many trades, order books, and klines.
*   A trade pair has many klines at 1h / 1min / 1s frequency.
*   A trade pair on a specific exchange has many order books over about 1 hour.
*   A trade pair on a specific exchange has many trades over about 2 hours.
*   A blockchain can be supported by many exchanges.
*   An exchange can support many blockchains.

> Note: To avoid mixing data from different exchanges, `Trades`, `Order Book`, and `Kline` should be linked to `Trade Pair + Exchange`, e.g., via a `TradePair_Exchange` associative entity or an `exchange_id` in each fact table.

### Main Entities

*   Cryptocurrency
*   Blockchain
*   Trade Pair with USDT
*   Exchange
*   Cross-chain Bridge
*   Trades
*   Order Book
*   Kline

### Associative Entities

Associative entities are used to transform many-to-many relationships into one-to-many and many-to-one relationships:

*   `Blockchain_CrosschainBridge`
*   `Blockchain_Exchange`
*   `Cryptocurrency_Exchange`
*   `TradePair_Exchange` *(recommended, so trades/order books/klines are exchange-specific)*
*   `Cryptocurrency_Blockchain` *(recommended if multi-chain assets must be modeled)*

### Normalization

#### Step 1: First Normal Form (1NF)

One record in our tables stores only a single atomic piece of information. We eliminate non-atomic data in this step.

The trade pair is stored with separate `base_symbol` and `quote_symbol` fields. For example, `BTC/USDT` is represented as `base_symbol = BTC` and `quote_symbol = USDT`, rather than as one composite value.

#### Step 2: Second Normal Form (2NF)

For the blockchain TVL snapshot, we store one row per blockchain at one collection time. The key is `blockchain_id`, and TVL depends on `blockchain_id`. Since only one snapshot is stored, there is no partial dependency on a time component.

If multiple TVL snapshots are stored later, use a table such as `BlockchainTVL(blockchain_id, snapshot_time, tvl)` with a composite key `(blockchain_id, snapshot_time)`; then TVL depends on the full key.

#### Step 3: Third Normal Form (3NF)

In this step, we remove transitive dependencies.

We separate `Blockchain` and `Cryptocurrency` into different tables. If each cryptocurrency had exactly one blockchain and we stored blockchain descriptive attributes in the cryptocurrency table, those attributes would be transitively dependent on `blockchain_id`. Keeping a separate `Blockchain` table avoids this redundancy. If cryptocurrencies can exist on multiple blockchains, a `Cryptocurrency_Blockchain` mapping should be used.

Note: 3NF reduces data redundancy and update anomalies. It does **not** automatically mean the database is well indexed; indexing and query performance are separate design concerns.

#### Why Such a Degree of Normalization?

A database normalized to 3NF reduces data redundancy and update anomalies, which helps improve data accuracy and maintainability. Performance still needs to be addressed separately through indexing, query design, and appropriate denormalization if necessary.

## Efficient Data Input

### Load Data from CSV to Database

bash

    scp Chain_data_2024-11-16.csv <username>@<host>:/home/<username>/

> The original command used a non-standard `user@host@...` format; please replace it with the actual username and host.

sql

    LOAD DATA LOCAL INFILE "Chain_data_2024-11-16.csv"
    INTO TABLE CrossChainBridge
    FIELDS TERMINATED BY ','
    ENCLOSED BY '"'
    LINES TERMINATED BY '\n'
    IGNORE 1 LINES;

### Using Python to Insert Data

Python scripts are also used to insert data into the database.

## Design Process

### Data Extraction

We extracted data in various ways across many platforms. For example, we gathered trade data using WebSocket API. We also downloaded trade CSV data directly from a platform such as Binance and uploaded it to the server.

## ERD Diagram

>

# Cryptocurrency Liquidity Database — Design & Data

## Overview

This database is designed for business researchers to analyze cryptocurrency liquidity data. Liquidity measures the ease of exchanging a cryptocurrency without significantly impacting its price. The design collects trade data, order book data, blockchain TVL, cross-chain bridge TVL, kline data, and exchange trading volume.

## Data to Gather

*   **Trade data**: Used to analyze flowing price, trading volume over time, and, when aggressor/taker side is available, transaction direction.
*   **Bid/Ask price and Order Book**: Bid price is the price at which somebody is willing to buy; ask price is the price at which somebody wants to sell. A narrower bid-ask spread generally indicates higher liquidity, but spread alone is not sufficient; order book depth and price impact also matter. Order Book contains bid and ask orders and can be used to analyze cryptocurrency liquidity.
*   **Total Value Locked (TVL) of Blockchains**: Total value of assets locked in DeFi protocols on a blockchain. TVL is a proxy indicator for DeFi liquidity: more value locked may make assets easier to exchange on DeFi platforms, but TVL does not directly equal tradable depth.
*   **TVL of Cross-Chain Bridges**: A cross-chain bridge is a protocol used to transmit one asset from one blockchain to another. Bridge TVL is a key indicator of cross-chain bridge liquidity.
*   **Kline data**: Includes highest price, lowest price, open price, and close price. Kline data reflects price fluctuation and is an indirect indicator of liquidity; higher liquidity generally implies lower price impact for a given trade size, not necessarily lower price fluctuation in all cases.
*   **Total Trading Volume of Exchanges**: Shows the value being traded on an exchange. The higher the value, the more liquid the exchange generally is. The statistical window (e.g., 24h volume) should be documented.

For order book, trade, and kline data, we gathered 8 trade pairs:

`BTC/USDT`, `ETH/USDT`, `SOL/USDT`, `ADA/USDT`, `DOGE/USDT`, `WBTC/USDT`, `WETH/USDT`, `LTC/USDT`

from 4 exchanges:

`Binance`, `Coinbase`, `OKX`, `Bitfinex`

## Time Period of Data

| Data Type                         | Time Period                                         | Frequency / Notes                                                        |
| :-------------------------------- | :-------------------------------------------------- | :----------------------------------------------------------------------- |
| Trade                             | From `2024-11-16 03:26:43` to `2024-11-16 05:24:43` | Every transaction for the selected pairs and exchanges during the period |
| Order Book                        | From `2024-11-16 03:26:40` to `2024-11-16 05:09:19` | `1s`                                                                     |
| TVL of Blockchains                | At `2024/11/16 08:00`                               | Single snapshot                                                          |
| TVL of Cross-Chain Bridges        | At `2024/11/16 00:00`                               | Single snapshot                                                          |
| Kline Data                        | From `2024-11-14 16:00` to `2024-11-15 16:00`       | `1h / 1min / 1s`                                                         |
| Total Trading Volume of Exchanges | At `2024-11-07 12:39:34`                            | Single snapshot; the volume window must be specified                     |

## Data Extraction

### Order Book Data

We extracted Order Book data using Python from API.

1.  Define coins to collect.
2.  Define API location for acquiring data.
3.  Get data of every coin.
4.  Check if data of a coin exists.
5.  If it exists, manage data.
6.  Send it to our database.

### Trades Data

We extracted Trades data using WebSocket.

1.  Subscribe to **trade channels**.
2.  Manage data acquired.
3.  Start to acquire and process data.
4.  Make threads to ensure the process of acquiring from different WebSockets runs together.

## ERD Design

### Business Rules

*   A cryptocurrency may be deployed on one or more blockchains. In this project, we record the primary blockchain mapping for the collected assets; if multi-chain assets are to be fully modeled, add a `Cryptocurrency_Blockchain` associative entity.
*   A blockchain contains one or many cryptocurrencies.
*   A cross-chain bridge connects two or more blockchains.
*   A blockchain can participate in one or many cross-chain bridges.
*   An exchange lists one or many cryptocurrencies.
*   A cryptocurrency can be listed on many exchanges.
*   In this dataset, each base cryptocurrency is represented by one USDT pair symbol; however, the same pair symbol can be listed on multiple exchanges.
*   A USDT trade pair belongs to exactly one base cryptocurrency and is listed on one or more exchanges.
*   A trade pair on a specific exchange has many trades, order books, and klines.
*   A trade pair has many klines at 1h / 1min / 1s frequency.
*   A trade pair on a specific exchange has many order books over about 1 hour.
*   A trade pair on a specific exchange has many trades over about 2 hours.
*   A blockchain can be supported by many exchanges.
*   An exchange can support many blockchains.

> Note: To avoid mixing data from different exchanges, `Trades`, `Order Book`, and `Kline` should be linked to `Trade Pair + Exchange`, e.g., via a `TradePair_Exchange` associative entity or an `exchange_id` in each fact table.

### Main Entities

*   Cryptocurrency
*   Blockchain
*   Trade Pair with USDT
*   Exchange
*   Cross-chain Bridge
*   Trades
*   Order Book
*   Kline

### Associative Entities

Associative entities are used to transform many-to-many relationships into one-to-many and many-to-one relationships:

*   `Blockchain_CrosschainBridge`
*   `Blockchain_Exchange`
*   `Cryptocurrency_Exchange`
*   `TradePair_Exchange` *(recommended, so trades/order books/klines are exchange-specific)*
*   `Cryptocurrency_Blockchain` *(recommended if multi-chain assets must be modeled)*

### Normalization

#### Step 1: First Normal Form (1NF)

One record in our tables stores only a single atomic piece of information. We eliminate non-atomic data in this step.

The trade pair is stored with separate `base_symbol` and `quote_symbol` fields. For example, `BTC/USDT` is represented as `base_symbol = BTC` and `quote_symbol = USDT`, rather than as one composite value.

#### Step 2: Second Normal Form (2NF)

For the blockchain TVL snapshot, we store one row per blockchain at one collection time. The key is `blockchain_id`, and TVL depends on `blockchain_id`. Since only one snapshot is stored, there is no partial dependency on a time component.

If multiple TVL snapshots are stored later, use a table such as `BlockchainTVL(blockchain_id, snapshot_time, tvl)` with a composite key `(blockchain_id, snapshot_time)`; then TVL depends on the full key.

#### Step 3: Third Normal Form (3NF)

In this step, we remove transitive dependencies.

We separate `Blockchain` and `Cryptocurrency` into different tables. If each cryptocurrency had exactly one blockchain and we stored blockchain descriptive attributes in the cryptocurrency table, those attributes would be transitively dependent on `blockchain_id`. Keeping a separate `Blockchain` table avoids this redundancy. If cryptocurrencies can exist on multiple blockchains, a `Cryptocurrency_Blockchain` mapping should be used.

Note: 3NF reduces data redundancy and update anomalies. It does **not** automatically mean the database is well indexed; indexing and query performance are separate design concerns.

#### Why Such a Degree of Normalization?

A database normalized to 3NF reduces data redundancy and update anomalies, which helps improve data accuracy and maintainability. Performance still needs to be addressed separately through indexing, query design, and appropriate denormalization if necessary.

## Efficient Data Input

### Load Data from CSV to Database

bash

    scp Chain_data_2024-11-16.csv <username>@<host>:/home/<username>/

> The original command used a non-standard `user@host@...` format; please replace it with the actual username and host.

sql

    LOAD DATA LOCAL INFILE "Chain_data_2024-11-16.csv"
    INTO TABLE CrossChainBridge
    FIELDS TERMINATED BY ','
    ENCLOSED BY '"'
    LINES TERMINATED BY '\n'
    IGNORE 1 LINES;

### Using Python to Insert Data

Python scripts are also used to insert data into the database.

## Design Process

### Data Extraction

We extracted data in various ways across many platforms. For example, we gathered trade data using WebSocket API. We also downloaded trade CSV data directly from a platform such as Binance and uploaded it to the server.

## ERD Diagram
<img width="593" height="480" alt="Screenshot 2026-11-27 at 5 20 53 PM" src="https://github.com/user-attachments/assets/c2f6e1b0-b771-484d-adfa-c11917cdcced" />

