from typing import Dict, List, Any, Optional
from database import DatabaseManager
from market_data import MarketDataGenerator


class PositionManager:
    def __init__(self, db_manager: DatabaseManager, market_generator: MarketDataGenerator):
        self.db_manager = db_manager
        self.market_generator = market_generator

    def get_positions_with_profit(self) -> List[Dict[str, Any]]:
        positions = self.db_manager.get_all_positions()
        result = []
        total_market_value = 0.0
        total_cost = 0.0

        for pos in positions:
            stock_code = pos['stock_code']
            current_price = self.market_generator.get_current_price(stock_code)
            if current_price is None:
                continue

            quantity = pos['quantity']
            avg_cost = pos['avg_cost']
            market_value = current_price * quantity
            cost_value = avg_cost * quantity
            profit = market_value - cost_value
            profit_percent = (profit / cost_value * 100) if cost_value > 0 else 0.0

            total_market_value += market_value
            total_cost += cost_value

            result.append({
                'stock_code': stock_code,
                'stock_name': pos['stock_name'],
                'quantity': quantity,
                'avg_cost': round(avg_cost, 2),
                'current_price': round(current_price, 2),
                'market_value': round(market_value, 2),
                'cost_value': round(cost_value, 2),
                'profit': round(profit, 2),
                'profit_percent': round(profit_percent, 2)
            })

        return result

    def get_total_assets(self) -> Dict[str, Any]:
        cash = self.db_manager.get_current_cash()
        positions = self.get_positions_with_profit()

        total_market_value = sum(p['market_value'] for p in positions)
        total_profit = sum(p['profit'] for p in positions)
        total_assets = cash + total_market_value

        return {
            'cash': round(cash, 2),
            'total_market_value': round(total_market_value, 2),
            'total_profit': round(total_profit, 2),
            'total_assets': round(total_assets, 2),
            'profit_percent': round((total_profit / 100000.0 * 100) if total_assets > 0 else 0.0, 2)
        }

    def add_buy_position(self, stock_code: str, stock_name: str, quantity: int, price: float):
        amount = quantity * price
        self.db_manager.add_cash_flow('买入', -amount, f'买入{stock_name} {quantity}股，价格{price}')
        self.db_manager.add_trade_history(stock_code, '买入', quantity, price)

        existing = self.db_manager.get_position(stock_code)
        if existing and existing['quantity'] > 0:
            old_quantity = existing['quantity']
            old_cost = existing['avg_cost']
            old_total = old_quantity * old_cost
            new_total = old_total + amount
            new_quantity = old_quantity + quantity
            new_avg_cost = new_total / new_quantity
        else:
            new_quantity = quantity
            new_avg_cost = price

        self.db_manager.update_position(stock_code, stock_name, new_quantity, new_avg_cost)

    def add_sell_position(self, stock_code: str, stock_name: str, quantity: int, price: float) -> bool:
        existing = self.db_manager.get_position(stock_code)
        if not existing or existing['quantity'] < quantity:
            return False

        amount = quantity * price
        self.db_manager.add_cash_flow('卖出', amount, f'卖出{stock_name} {quantity}股，价格{price}')
        self.db_manager.add_trade_history(stock_code, '卖出', quantity, price)

        new_quantity = existing['quantity'] - quantity
        if new_quantity > 0:
            self.db_manager.update_position(stock_code, stock_name, new_quantity, existing['avg_cost'])
        else:
            self.db_manager.update_position(stock_code, stock_name, 0, 0.0)

        return True

    def get_available_quantity(self, stock_code: str) -> int:
        position = self.db_manager.get_position(stock_code)
        return position['quantity'] if position else 0
