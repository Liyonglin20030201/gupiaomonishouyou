from typing import Tuple, Optional, Dict, Any
from database import DatabaseManager
from position_manager import PositionManager
from market_data import MarketDataGenerator


class TradeEngine:
    def __init__(self, db_manager: DatabaseManager, position_manager: PositionManager,
                 market_generator: MarketDataGenerator):
        self.db_manager = db_manager
        self.position_manager = position_manager
        self.market_generator = market_generator

    def validate_buy_order(self, stock_code: str, quantity: int, price: float) -> Tuple[bool, str]:
        if quantity <= 0 or quantity % 100 != 0:
            return False, "买入数量必须是100的正整数倍"

        if price <= 0:
            return False, "价格必须大于0"

        stock = self.market_generator.stocks.get(stock_code)
        if not stock:
            return False, f"股票代码 {stock_code} 不存在"

        current_price = self.market_generator.get_current_price(stock_code)
        if current_price:
            max_buy_price = current_price * 1.03
            if price > max_buy_price:
                return False, f"买入价格不能高于当前市价的3%。当前市价: {current_price:.2f}，最高可买入: {max_buy_price:.2f}"

        total_amount = quantity * price
        current_cash = self.db_manager.get_current_cash()

        if total_amount > current_cash:
            return False, f"可用资金不足。需要 {total_amount:.2f} 元，当前可用 {current_cash:.2f} 元"

        return True, "校验通过"

    def validate_sell_order(self, stock_code: str, quantity: int, price: float) -> Tuple[bool, str]:
        if quantity <= 0 or quantity % 100 != 0:
            return False, "卖出数量必须是100的正整数倍"

        if price <= 0:
            return False, "价格必须大于0"

        stock = self.market_generator.stocks.get(stock_code)
        if not stock:
            return False, f"股票代码 {stock_code} 不存在"

        current_price = self.market_generator.get_current_price(stock_code)
        if current_price:
            min_sell_price = current_price * 0.97
            if price < min_sell_price:
                return False, f"卖出价格不能低于当前市价的3%。当前市价: {current_price:.2f}，最低可卖出: {min_sell_price:.2f}"

        available = self.position_manager.get_available_quantity(stock_code)
        if quantity > available:
            return False, f"可用持仓不足。需要卖出 {quantity} 股，当前可用 {available} 股"

        return True, "校验通过"

    def execute_buy(self, stock_code: str, quantity: int, price: float) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        valid, msg = self.validate_buy_order(stock_code, quantity, price)
        if not valid:
            return False, msg, None

        stock = self.market_generator.stocks.get(stock_code)
        if not stock:
            return False, "股票不存在", None

        self.position_manager.add_buy_position(stock_code, stock['stock_name'], quantity, price)

        result = {
            'stock_code': stock_code,
            'stock_name': stock['stock_name'],
            'trade_type': '买入',
            'quantity': quantity,
            'price': price,
            'amount': quantity * price
        }

        return True, "买入成功", result

    def execute_sell(self, stock_code: str, quantity: int, price: float) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        valid, msg = self.validate_sell_order(stock_code, quantity, price)
        if not valid:
            return False, msg, None

        stock = self.market_generator.stocks.get(stock_code)
        if not stock:
            return False, "股票不存在", None

        success = self.position_manager.add_sell_position(stock_code, stock['stock_name'], quantity, price)
        if not success:
            return False, "卖出失败，持仓不足", None

        result = {
            'stock_code': stock_code,
            'stock_name': stock['stock_name'],
            'trade_type': '卖出',
            'quantity': quantity,
            'price': price,
            'amount': quantity * price
        }

        return True, "卖出成功", result
