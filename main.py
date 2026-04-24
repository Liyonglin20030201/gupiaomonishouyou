import tkinter as tk
from tkinter import ttk, messagebox
import random
from datetime import datetime

from database import DatabaseManager
from market_data import MarketDataGenerator
from position_manager import PositionManager
from trade_engine import TradeEngine
from news_event import NewsEventManager, NewsEvent
from ui_components import (
    KLineChart, DashboardGauge, OrderBookPanel,
    OrderPanel, PositionPanel, NewsPopup
)


class StockTradingGame:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("股票模拟交易手游")
        self.root.geometry("1400x900")
        self.root.minsize(1200, 800)

        self.db_manager = DatabaseManager()
        self.market_generator = MarketDataGenerator(self.db_manager.get_all_stocks())
        self.position_manager = PositionManager(self.db_manager, self.market_generator)
        self.trade_engine = TradeEngine(self.db_manager, self.position_manager, self.market_generator)
        self.news_manager = NewsEventManager(self.market_generator, self.on_news_triggered)

        self.selected_stock_code = list(self.market_generator.stocks.keys())[0] if self.market_generator.stocks else None

        self.news_popup = NewsPopup(self.root)

        self.market_refresh_interval = 3000
        self.next_news_time = 0

        self._setup_styles()
        self._create_ui()
        self._bind_events()

        self.refresh_all()
        self.start_auto_refresh()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')

        self.root.configure(bg="#0a0a1a")

        style.configure("TFrame", background="#0a0a1a")
        style.configure("TLabel", background="#0a0a1a", foreground="#ffffff")
        style.configure("TLabelframe", background="#0a0a1a", foreground="#ffffff")
        style.configure("TLabelframe.Label", background="#0a0a1a", foreground="#ffffff")
        style.configure("Treeview",
                        background="#1a1a2e",
                        foreground="#ffffff",
                        fieldbackground="#1a1a2e",
                        rowheight=20)
        style.configure("Treeview.Heading",
                        background="#2a2a4e",
                        foreground="#ffffff")
        style.map('Treeview', background=[('selected', '#4a4a8e')])

        style.configure("TCombobox",
                        fieldbackground="#1a1a2e",
                        background="#1a1a2e",
                        foreground="#ffffff")
        style.configure("TEntry",
                        fieldbackground="#1a1a2e",
                        foreground="#ffffff")
        style.configure("TButton",
                        background="#3a3a5e",
                        foreground="#ffffff",
                        padding=5)
        style.map("TButton",
                   background=[('active', '#5a5a8e')])

    def _create_ui(self):
        self.main_paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        self.main_paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.left_frame = ttk.Frame(self.main_paned)
        self.main_paned.add(self.left_frame, weight=3)

        self.right_frame = ttk.Frame(self.main_paned)
        self.main_paned.add(self.right_frame, weight=1)

        self._create_left_panel()
        self._create_right_panel()

    def _create_left_panel(self):
        top_frame = ttk.Frame(self.left_frame)
        top_frame.pack(fill=tk.BOTH, expand=True)

        toolbar_frame = ttk.Frame(top_frame)
        toolbar_frame.pack(fill=tk.X, pady=5)

        ttk.Label(toolbar_frame, text="选择股票:").pack(side=tk.LEFT, padx=5)

        self.stock_combobox = ttk.Combobox(toolbar_frame, width=25)
        self.stock_combobox.pack(side=tk.LEFT, padx=5)

        stocks = self.market_generator.get_all_stocks_info()
        stock_values = [f"{s['stock_code']} - {s['stock_name']}" for s in stocks]
        self.stock_combobox['values'] = stock_values
        if stock_values:
            self.stock_combobox.set(stock_values[0])

        ttk.Button(toolbar_frame, text="刷新行情", command=self.manual_refresh).pack(side=tk.LEFT, padx=5)

        self.auto_refresh_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            toolbar_frame, text="自动刷新(3秒)", variable=self.auto_refresh_var
        ).pack(side=tk.LEFT, padx=5)

        self.status_label = ttk.Label(toolbar_frame, text="", foreground="#888")
        self.status_label.pack(side=tk.RIGHT, padx=5)

        chart_frame = ttk.LabelFrame(top_frame, text="K线图 (MA5/MA10)", padding=5)
        chart_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.chart_canvas = tk.Canvas(
            chart_frame, bg="#0a0a1a", highlightthickness=0
        )
        self.chart_canvas.pack(fill=tk.BOTH, expand=True)
        self.kline_chart = KLineChart(self.chart_canvas, width=800, height=400)

        position_frame = ttk.LabelFrame(self.left_frame, text="持仓列表", padding=5)
        position_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.position_panel = PositionPanel(position_frame)
        self.position_panel.pack(fill=tk.BOTH, expand=True)

    def _create_right_panel(self):
        gauge_frame = ttk.LabelFrame(self.right_frame, text="总资产仪表盘", padding=5)
        gauge_frame.pack(fill=tk.X, pady=5)

        self.gauge_canvas = tk.Canvas(
            gauge_frame, bg="#0a0a1a", height=120, highlightthickness=0
        )
        self.gauge_canvas.pack(fill=tk.X)
        self.dashboard_gauge = DashboardGauge(self.gauge_canvas, width=250, height=120)

        self.order_book_panel = OrderBookPanel(self.right_frame)
        self.order_book_panel.pack(fill=tk.X, pady=5)

        self.order_panel = OrderPanel(
            self.right_frame,
            on_buy=self.on_buy_click,
            on_sell=self.on_sell_click
        )
        self.order_panel.pack(fill=tk.X, pady=5)

        stocks = self.market_generator.get_all_stocks_info()
        self.order_panel.set_stock_list(stocks)

        cash = self.db_manager.get_current_cash()
        self.order_panel.update_available_cash(cash)

        news_frame = ttk.LabelFrame(self.right_frame, text="新闻事件状态", padding=5)
        news_frame.pack(fill=tk.X, pady=5)

        self.news_status_label = ttk.Label(
            news_frame, text="当前无新闻事件影响", foreground="#888"
        )
        self.news_status_label.pack(fill=tk.X, pady=5)

        self.news_timer_label = ttk.Label(
            news_frame, text="", foreground="#888"
        )
        self.news_timer_label.pack(fill=tk.X)

        info_frame = ttk.LabelFrame(self.right_frame, text="行情信息", padding=5)
        info_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.stock_info_text = tk.Text(
            info_frame, bg="#1a1a2e", fg="#fff", height=8,
            font=("Consolas", 9), wrap=tk.WORD
        )
        self.stock_info_text.pack(fill=tk.BOTH, expand=True)

    def _bind_events(self):
        self.stock_combobox.bind("<<ComboboxSelected>>", self.on_stock_selected)
        self.stock_combobox.bind("<KeyRelease>", self.on_stock_input)
        self.order_panel.stock_code_entry.bind("<<ComboboxSelected>>", self.on_order_stock_selected)
        self.chart_canvas.bind("<Configure>", self.on_chart_resize)

    def on_stock_selected(self, event=None):
        selection = self.stock_combobox.get()
        if " - " in selection:
            self.selected_stock_code = selection.split(" - ")[0]
            self.refresh_chart()
            self.refresh_order_book()
            self.refresh_stock_info()
            self.update_order_panel_stock()

    def on_stock_input(self, event=None):
        pass

    def on_order_stock_selected(self, event=None):
        code = self.order_panel.get_stock_code()
        if code:
            stock = self.market_generator.stocks.get(code)
            if stock:
                for i, val in enumerate(self.stock_combobox['values']):
                    if val.startswith(code):
                        self.stock_combobox.current(i)
                        break
                self.selected_stock_code = code
                current_price = self.market_generator.get_current_price(code)
                if current_price:
                    self.order_panel.set_price(current_price)

                available = self.position_manager.get_available_quantity(code)
                self.order_panel.update_available_position(available)

    def on_chart_resize(self, event=None):
        if event.width > 100 and event.height > 100:
            self.kline_chart.width = event.width
            self.kline_chart.height = event.height
            self.refresh_chart()

    def on_news_triggered(self, event: NewsEvent):
        self.news_popup.show(event.title, event.content, event.price_offset)
        self.update_news_status()

    def on_buy_click(self):
        stock_code = self.order_panel.get_stock_code()
        price = self.order_panel.get_price()
        quantity = self.order_panel.get_quantity()

        if not stock_code:
            messagebox.showerror("错误", "请选择股票代码")
            return
        if price is None or price <= 0:
            messagebox.showerror("错误", "请输入有效的价格")
            return
        if quantity is None or quantity <= 0:
            messagebox.showerror("错误", "请输入有效的数量(手)")
            return

        success, msg, result = self.trade_engine.execute_buy(stock_code, quantity, price)

        if success:
            messagebox.showinfo("买入成功",
                f"股票: {result['stock_name']}\n"
                f"数量: {result['quantity']}股\n"
                f"价格: {result['price']:.2f}\n"
                f"金额: {result['amount']:.2f}")
            self.refresh_all()
        else:
            messagebox.showerror("买入失败", msg)

    def on_sell_click(self):
        stock_code = self.order_panel.get_stock_code()
        price = self.order_panel.get_price()
        quantity = self.order_panel.get_quantity()

        if not stock_code:
            messagebox.showerror("错误", "请选择股票代码")
            return
        if price is None or price <= 0:
            messagebox.showerror("错误", "请输入有效的价格")
            return
        if quantity is None or quantity <= 0:
            messagebox.showerror("错误", "请输入有效的数量(手)")
            return

        success, msg, result = self.trade_engine.execute_sell(stock_code, quantity, price)

        if success:
            messagebox.showinfo("卖出成功",
                f"股票: {result['stock_name']}\n"
                f"数量: {result['quantity']}股\n"
                f"价格: {result['price']:.2f}\n"
                f"金额: {result['amount']:.2f}")
            self.refresh_all()
        else:
            messagebox.showerror("卖出失败", msg)

    def update_order_panel_stock(self):
        if not self.selected_stock_code:
            return

        stock = self.market_generator.stocks.get(self.selected_stock_code)
        if stock:
            for i, val in enumerate(self.order_panel.stock_code_entry['values']):
                if val.startswith(self.selected_stock_code):
                    self.order_panel.stock_code_entry.current(i)
                    break

            current_price = self.market_generator.get_current_price(self.selected_stock_code)
            if current_price:
                self.order_panel.set_price(current_price)

            available = self.position_manager.get_available_quantity(self.selected_stock_code)
            self.order_panel.update_available_position(available)

    def manual_refresh(self):
        self.refresh_market_prices()
        self.refresh_all()
        self.status_label.config(text=f"手动刷新 - {datetime.now().strftime('%H:%M:%S')}")

    def refresh_market_prices(self):
        self.market_generator.refresh_all_prices()
        for code in self.market_generator.stocks:
            self.market_generator.update_kline_with_tick(code)

    def refresh_chart(self):
        if not self.selected_stock_code:
            return

        df = self.market_generator.get_kline_data(self.selected_stock_code)
        stock = self.market_generator.stocks.get(self.selected_stock_code, {})
        stock_name = stock.get('stock_name', self.selected_stock_code)

        self.kline_chart.draw_chart(df, self.selected_stock_code, stock_name)

    def refresh_order_book(self):
        if not self.selected_stock_code:
            return

        order_book = self.market_generator.get_order_book(self.selected_stock_code)
        bid = order_book.get('bid', [])
        ask = order_book.get('ask', [])

        for i in range(5):
            if i < len(bid):
                price, qty = bid[i]
                getattr(self.order_book_panel, f"bid_{i+1}_price").config(text=f"{price:.2f}")
                getattr(self.order_book_panel, f"bid_{i+1}_volume").config(text=f"{qty:,}")
            else:
                getattr(self.order_book_panel, f"bid_{i+1}_price").config(text="--")
                getattr(self.order_book_panel, f"bid_{i+1}_volume").config(text="--")

            if i < len(ask):
                price, qty = ask[i]
                getattr(self.order_book_panel, f"ask_{i+1}_price").config(text=f"{price:.2f}")
                getattr(self.order_book_panel, f"ask_{i+1}_volume").config(text=f"{qty:,}")
            else:
                getattr(self.order_book_panel, f"ask_{i+1}_price").config(text="--")
                getattr(self.order_book_panel, f"ask_{i+1}_volume").config(text="--")

    def refresh_dashboard(self):
        assets = self.position_manager.get_total_assets()
        self.dashboard_gauge.draw_gauge(assets['total_assets'], 100000.0)

        self.order_panel.update_available_cash(assets['cash'])

        if self.selected_stock_code:
            available = self.position_manager.get_available_quantity(self.selected_stock_code)
            self.order_panel.update_available_position(available)

    def refresh_positions(self):
        positions = self.position_manager.get_positions_with_profit()
        self.position_panel.update(positions)

    def refresh_stock_info(self):
        if not self.selected_stock_code:
            return

        self.stock_info_text.delete(1.0, tk.END)

        stock = self.market_generator.stocks.get(self.selected_stock_code)
        if not stock:
            return

        current_price = self.market_generator.get_current_price(self.selected_stock_code)
        offset = self.market_generator.get_price_offset(self.selected_stock_code)

        df = self.market_generator.get_kline_data(self.selected_stock_code)
        if df is not None and len(df) > 1:
            prev_close = df.iloc[-2]['close'] if len(df) > 1 else current_price
            change = current_price - prev_close if current_price and prev_close else 0
            change_pct = (change / prev_close * 100) if prev_close and prev_close != 0 else 0
        else:
            change = 0
            change_pct = 0

        from technical_indicators import TechnicalIndicators
        ma_values = TechnicalIndicators.get_latest_ma_values(df) if df is not None else {'ma5': None, 'ma10': None}

        info_text = f"""股票代码: {self.selected_stock_code}
股票名称: {stock['stock_name']}
所属行业: {stock['industry']}
当前价格: {current_price:.2f}
涨跌幅: {change:+.2f} ({change_pct:+.2f}%)
MA5: {ma_values['ma5'] if ma_values['ma5'] else '--'}
MA10: {ma_values['ma10'] if ma_values['ma10'] else '--'}
波动率: {stock['volatility']*100:.1f}%
新闻偏移: {offset*100:+.2f}%
"""
        self.stock_info_text.insert(tk.END, info_text)

    def update_news_status(self):
        if self.news_manager.has_active_event():
            event = self.news_manager.current_event
            remaining = self.news_manager.get_remaining_duration() or 0
            self.news_status_label.config(
                text=f"当前事件: {event.title}",
                foreground="#ff4757" if event.price_offset >= 0 else "#2ed573"
            )
            self.news_timer_label.config(
                text=f"剩余时间: {remaining}秒"
            )
        else:
            self.news_status_label.config(
                text="当前无新闻事件影响",
                foreground="#888"
            )
            self.news_timer_label.config(text="")

    def refresh_all(self):
        self.refresh_chart()
        self.refresh_order_book()
        self.refresh_dashboard()
        self.refresh_positions()
        self.refresh_stock_info()
        self.update_news_status()

    def start_auto_refresh(self):
        self.do_auto_refresh()
        self.news_refresh_timer()

    def do_auto_refresh(self):
        if self.auto_refresh_var.get():
            self.refresh_market_prices()
            self.refresh_all()
            self.status_label.config(text=f"自动刷新 - {datetime.now().strftime('%H:%M:%S')}")

        self.root.after(self.market_refresh_interval, self.do_auto_refresh)

    def news_refresh_timer(self):
        self.news_manager.check_event_expired()

        if not self.news_manager.has_active_event():
            if self.next_news_time <= 0:
                interval = self.news_manager.get_next_trigger_interval()
                self.next_news_time = interval
            else:
                self.next_news_time -= 1

            if self.next_news_time <= 0:
                self.news_manager.trigger_random_event()
                self.next_news_time = 0
        else:
            self.next_news_time = 0

        self.update_news_status()
        self.root.after(1000, self.news_refresh_timer)


def main():
    root = tk.Tk()
    app = StockTradingGame(root)
    root.mainloop()


if __name__ == "__main__":
    main()
