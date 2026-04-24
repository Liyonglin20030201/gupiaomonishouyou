import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta


class MarketDataGenerator:
    def __init__(self, stocks: List[Dict[str, Any]]):
        self.stocks = {s['stock_code']: s for s in stocks}
        self.current_prices: Dict[str, float] = {}
        self.historical_data: Dict[str, pd.DataFrame] = {}
        self.price_offsets: Dict[str, float] = {}
        self._init_stock_data()

    def _init_stock_data(self):
        for code, stock in self.stocks.items():
            base_price = stock['base_price']
            volatility = stock['volatility']
            self.current_prices[code] = base_price
            self.price_offsets[code] = 0.0
            self.historical_data[code] = self._generate_initial_kline(base_price, volatility, 30)

    def _generate_initial_kline(self, base_price: float, volatility: float, days: int) -> pd.DataFrame:
        np.random.seed(hash(base_price) % 2**32)
        dates = []
        opens = []
        highs = []
        lows = []
        closes = []
        volumes = []

        current_price = base_price
        start_date = datetime.now() - timedelta(days=days)

        for i in range(days):
            date = start_date + timedelta(days=i)
            dates.append(date)

            open_price = current_price
            change = np.random.normal(0, volatility)
            close_price = open_price * (1 + change)

            high_price = max(open_price, close_price) * (1 + np.random.uniform(0, volatility))
            low_price = min(open_price, close_price) * (1 - np.random.uniform(0, volatility))
            volume = int(np.random.uniform(1000, 10000) * 100)

            opens.append(round(open_price, 2))
            highs.append(round(high_price, 2))
            lows.append(round(low_price, 2))
            closes.append(round(close_price, 2))
            volumes.append(volume)

            current_price = close_price

        return pd.DataFrame({
            'date': dates,
            'open': opens,
            'high': highs,
            'low': lows,
            'close': closes,
            'volume': volumes
        })

    def refresh_price(self, stock_code: str) -> float:
        stock = self.stocks.get(stock_code)
        if not stock:
            return self.current_prices.get(stock_code, 0)

        volatility = stock['volatility']
        current_price = self.current_prices[stock_code]
        offset = self.price_offsets.get(stock_code, 0.0)

        change = np.random.normal(0, volatility)
        new_price = current_price * (1 + change + offset)

        min_price = stock['base_price'] * 0.5
        max_price = stock['base_price'] * 2.0
        new_price = max(min_price, min(max_price, new_price))

        self.current_prices[stock_code] = round(new_price, 2)
        return self.current_prices[stock_code]

    def refresh_all_prices(self) -> Dict[str, float]:
        for code in self.stocks:
            self.refresh_price(code)
        return self.current_prices.copy()

    def get_current_price(self, stock_code: str) -> Optional[float]:
        return self.current_prices.get(stock_code)

    def get_kline_data(self, stock_code: str) -> Optional[pd.DataFrame]:
        return self.historical_data.get(stock_code)

    def update_kline_with_tick(self, stock_code: str):
        df = self.historical_data.get(stock_code)
        if df is None or df.empty:
            return

        current_price = self.current_prices[stock_code]
        last_row = df.iloc[-1]
        today = datetime.now().date()
        last_date = last_row['date'].date()

        if today == last_date:
            new_high = max(last_row['high'], current_price)
            new_low = min(last_row['low'], current_price)
            df.iloc[-1, df.columns.get_loc('high')] = new_high
            df.iloc[-1, df.columns.get_loc('low')] = new_low
            df.iloc[-1, df.columns.get_loc('close')] = current_price
            df.iloc[-1, df.columns.get_loc('volume')] += int(np.random.uniform(100, 1000))
        else:
            new_row = pd.DataFrame([{
                'date': datetime.now(),
                'open': current_price,
                'high': current_price,
                'low': current_price,
                'close': current_price,
                'volume': int(np.random.uniform(1000, 5000))
            }])
            self.historical_data[stock_code] = pd.concat([df, new_row], ignore_index=True)
            self.historical_data[stock_code] = self.historical_data[stock_code].tail(30)

    def set_price_offset(self, stock_code: str, offset: float):
        self.price_offsets[stock_code] = offset

    def get_price_offset(self, stock_code: str) -> float:
        return self.price_offsets.get(stock_code, 0.0)

    def get_all_stocks_info(self) -> List[Dict[str, Any]]:
        result = []
        for code, stock in self.stocks.items():
            info = stock.copy()
            info['current_price'] = self.current_prices.get(code)
            result.append(info)
        return result

    def get_order_book(self, stock_code: str) -> Dict[str, Any]:
        price = self.current_prices.get(stock_code, 10.0)
        stock = self.stocks.get(stock_code)

        if stock:
            volatility = stock['volatility']
            price_step = max(0.001, volatility * 0.5)
        else:
            price_step = 0.002

        bid_prices = []
        ask_prices = []

        for i in range(1, 6):
            bid_price = round(price * (1 - i * price_step), 2)
            bid_prices.append(bid_price)

            ask_price = round(price * (1 + i * price_step), 2)
            ask_prices.append(ask_price)

        base_qty = int(np.random.uniform(100, 500)) * 100
        bid_quantities = []
        ask_quantities = []

        for i in range(5):
            depth_multiplier = 1 + i * 0.5
            qty_variation = np.random.uniform(0.7, 1.3)
            bid_qty = int(base_qty * depth_multiplier * qty_variation)
            bid_quantities.append(int(round(bid_qty / 100) * 100))

            ask_qty = int(base_qty * depth_multiplier * qty_variation)
            ask_quantities.append(int(round(ask_qty / 100) * 100))

        return {
            'bid': list(zip(bid_prices, bid_quantities)),
            'ask': list(zip(ask_prices, ask_quantities)),
            'current_price': price
        }
