import sqlite3
from datetime import datetime
from typing import Optional, List, Dict, Any
import os


class DatabaseManager:
    def __init__(self, db_path: str = "stock_game.db"):
        self.db_path = db_path
        self.init_database()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_database(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trade_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_code TEXT NOT NULL,
                trade_type TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                price REAL NOT NULL,
                amount REAL NOT NULL,
                trade_time TEXT NOT NULL
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS cash_flow (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                amount REAL NOT NULL,
                balance REAL NOT NULL,
                description TEXT,
                record_time TEXT NOT NULL
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS stock_volatility (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_code TEXT NOT NULL UNIQUE,
                stock_name TEXT NOT NULL,
                base_price REAL NOT NULL,
                volatility REAL NOT NULL,
                industry TEXT NOT NULL
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_code TEXT NOT NULL UNIQUE,
                stock_name TEXT NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 0,
                avg_cost REAL NOT NULL DEFAULT 0
            )
        ''')

        cursor.execute('SELECT COUNT(*) FROM cash_flow')
        if cursor.fetchone()[0] == 0:
            cursor.execute('''
                INSERT INTO cash_flow (type, amount, balance, description, record_time)
                VALUES (?, ?, ?, ?, ?)
            ''', ('初始资金', 100000.0, 100000.0, '游戏初始资金', datetime.now().isoformat()))

        cursor.execute('SELECT COUNT(*) FROM stock_volatility')
        if cursor.fetchone()[0] == 0:
            stocks = [
                ('000001', '平安银行', 12.50, 0.018, '金融'),
                ('600519', '贵州茅台', 1800.00, 0.012, '白酒'),
                ('000858', '五粮液', 150.00, 0.015, '白酒'),
                ('601318', '中国平安', 45.00, 0.016, '金融'),
                ('002594', '比亚迪', 280.00, 0.022, '新能源'),
                ('300750', '宁德时代', 180.00, 0.020, '新能源'),
                ('600036', '招商银行', 32.00, 0.014, '金融'),
                ('000568', '泸州老窖', 220.00, 0.016, '白酒'),
                ('300014', '亿纬锂能', 65.00, 0.021, '新能源'),
                ('000651', '格力电器', 40.00, 0.017, '家电'),
            ]
            for stock in stocks:
                cursor.execute('''
                    INSERT INTO stock_volatility (stock_code, stock_name, base_price, volatility, industry)
                    VALUES (?, ?, ?, ?, ?)
                ''', stock)

        conn.commit()
        conn.close()

    def get_all_stocks(self) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM stock_volatility')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_stock(self, stock_code: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM stock_volatility WHERE stock_code = ?', (stock_code,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def get_current_cash(self) -> float:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT balance FROM cash_flow ORDER BY id DESC LIMIT 1')
        row = cursor.fetchone()
        conn.close()
        return row['balance'] if row else 100000.0

    def add_cash_flow(self, type_: str, amount: float, description: str = ""):
        conn = self.get_connection()
        cursor = conn.cursor()
        current_cash = self.get_current_cash()
        new_balance = current_cash + amount
        cursor.execute('''
            INSERT INTO cash_flow (type, amount, balance, description, record_time)
            VALUES (?, ?, ?, ?, ?)
        ''', (type_, amount, new_balance, description, datetime.now().isoformat()))
        conn.commit()
        conn.close()

    def add_trade_history(self, stock_code: str, trade_type: str, quantity: int, price: float):
        conn = self.get_connection()
        cursor = conn.cursor()
        amount = quantity * price
        cursor.execute('''
            INSERT INTO trade_history (stock_code, trade_type, quantity, price, amount, trade_time)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (stock_code, trade_type, quantity, price, amount, datetime.now().isoformat()))
        conn.commit()
        conn.close()

    def get_all_positions(self) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM positions WHERE quantity > 0')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_position(self, stock_code: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM positions WHERE stock_code = ?', (stock_code,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def update_position(self, stock_code: str, stock_name: str, quantity: int, avg_cost: float):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO positions (stock_code, stock_name, quantity, avg_cost)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(stock_code) DO UPDATE SET quantity = ?, avg_cost = ?
        ''', (stock_code, stock_name, quantity, avg_cost, quantity, avg_cost))
        conn.commit()
        conn.close()

    def get_trade_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM trade_history ORDER BY id DESC LIMIT ?
        ''', (limit,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
