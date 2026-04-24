import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
from typing import Optional, Dict, Any, List
from technical_indicators import TechnicalIndicators


class KLineChart:
    def __init__(self, canvas: tk.Canvas, width: int = 800, height: int = 400):
        self.canvas = canvas
        self.width = width
        self.height = height
        self.padding_left = 60
        self.padding_right = 20
        self.padding_top = 40
        self.padding_bottom = 60
        self.chart_width = width - self.padding_left - self.padding_right
        self.chart_height = height - self.padding_top - self.padding_bottom

        self.last_stock_code = None
        self.last_min_price = None
        self.last_max_price = None

    def clear_all(self):
        self.canvas.delete("all")
        self.last_stock_code = None
        self.last_min_price = None
        self.last_max_price = None

    def price_to_y(self, price: float, min_price: float, max_price: float) -> float:
        if max_price == min_price:
            return self.padding_top + self.chart_height / 2
        return self.padding_top + self.chart_height * (1 - (price - min_price) / (max_price - min_price))

    def draw_grid(self, min_price: float, max_price: float):
        self.canvas.create_rectangle(
            self.padding_left, self.padding_top,
            self.width - self.padding_right, self.height - self.padding_bottom,
            fill="#1a1a2e", outline="#444",
            tags=("grid",)
        )

        for i in range(5):
            y = self.padding_top + i * (self.chart_height / 4)
            self.canvas.create_line(
                self.padding_left, y, self.width - self.padding_right, y,
                fill="#333", dash=(2, 2),
                tags=("grid",)
            )
            price = max_price - i * (max_price - min_price) / 4
            self.canvas.create_text(
                self.padding_left - 5, y,
                text=f"{price:.2f}", fill="#aaa", anchor="e",
                tags=("grid",)
            )

    def draw_candlesticks(self, opens: np.ndarray, highs: np.ndarray, lows: np.ndarray, closes: np.ndarray,
                           min_price: float, max_price: float):
        if len(opens) == 0:
            return

        valid_indices = ~np.isnan(opens)
        opens = opens[valid_indices]
        highs = highs[valid_indices]
        lows = lows[valid_indices]
        closes = closes[valid_indices]

        if len(opens) == 0:
            return

        n = len(opens)
        candle_width = max(8, (self.chart_width - 20) / n * 0.6)
        candle_gap = (self.chart_width - 20) / n

        for i in range(n):
            open_p = opens[i]
            high_p = highs[i]
            low_p = lows[i]
            close_p = closes[i]

            x = self.padding_left + 10 + i * candle_gap + candle_gap / 2

            high_y = self.price_to_y(high_p, min_price, max_price)
            low_y = self.price_to_y(low_p, min_price, max_price)
            open_y = self.price_to_y(open_p, min_price, max_price)
            close_y = self.price_to_y(close_p, min_price, max_price)

            if close_p >= open_p:
                color = "#ff4757"
                fill_color = "#ff4757"
            else:
                color = "#2ed573"
                fill_color = "#2ed573"

            self.canvas.create_line(x, high_y, x, low_y, fill=color, width=1, tags=("candle",))

            body_top = min(open_y, close_y)
            body_bottom = max(open_y, close_y)
            if body_bottom - body_top < 2:
                self.canvas.create_line(
                    x - candle_width / 2, body_top,
                    x + candle_width / 2, body_top,
                    fill=color, width=1, tags=("candle",)
                )
            else:
                self.canvas.create_rectangle(
                    x - candle_width / 2, body_top,
                    x + candle_width / 2, body_bottom,
                    outline=color, fill=fill_color, tags=("candle",)
                )

    def draw_ma_lines(self, ma5: np.ndarray, ma10: np.ndarray, closes: np.ndarray,
                      min_price: float, max_price: float):
        n = len(closes)
        if n == 0:
            return

        candle_gap = (self.chart_width - 20) / n

        valid_ma5 = ~np.isnan(ma5)
        valid_ma10 = ~np.isnan(ma10)

        points5 = []
        for i in range(n):
            if valid_ma5[i]:
                x = self.padding_left + 10 + i * candle_gap + candle_gap / 2
                y = self.price_to_y(ma5[i], min_price, max_price)
                points5.append((x, y))

        points10 = []
        for i in range(n):
            if valid_ma10[i]:
                x = self.padding_left + 10 + i * candle_gap + candle_gap / 2
                y = self.price_to_y(ma10[i], min_price, max_price)
                points10.append((x, y))

        if len(points5) > 1:
            for i in range(len(points5) - 1):
                self.canvas.create_line(
                    points5[i][0], points5[i][1],
                    points5[i + 1][0], points5[i + 1][1],
                    fill="#feca57", width=1.5, tags=("ma",)
                )

        if len(points10) > 1:
            for i in range(len(points10) - 1):
                self.canvas.create_line(
                    points10[i][0], points10[i][1],
                    points10[i + 1][0], points10[i + 1][1],
                    fill="#54a0ff", width=1.5, tags=("ma",)
                )

    def draw_chart(self, df, stock_code: str, stock_name: str):
        if df is None or df.empty:
            self.clear_all()
            self.canvas.create_text(
                self.width / 2, self.height / 2,
                text="暂无数据", fill="#888", font=("Arial", 14), tags=("title",)
            )
            return

        opens, highs, lows, closes, ma5, ma10 = TechnicalIndicators.prepare_chart_data(df)

        if len(closes) == 0:
            self.clear_all()
            self.canvas.create_text(
                self.width / 2, self.height / 2,
                text="数据不足", fill="#888", font=("Arial", 14), tags=("title",)
            )
            return

        valid_indices = ~np.isnan(lows) & ~np.isnan(highs)
        if np.any(valid_indices):
            min_price = min(lows[valid_indices]) * 0.995
            max_price = max(highs[valid_indices]) * 1.005
        else:
            min_price = 0
            max_price = 100

        stock_changed = (self.last_stock_code != stock_code)
        price_range_changed = (self.last_min_price != min_price) or (self.last_max_price != max_price)

        if stock_changed or price_range_changed:
            self.clear_all()
            self.draw_grid(min_price, max_price)
            self.last_stock_code = stock_code
            self.last_min_price = min_price
            self.last_max_price = max_price
        else:
            self.canvas.delete("candle")
            self.canvas.delete("ma")
            self.canvas.delete("title")

        self.draw_candlesticks(opens, highs, lows, closes, min_price, max_price)
        self.draw_ma_lines(ma5, ma10, closes, min_price, max_price)

        current_price = closes[-1] if len(closes) > 0 else 0
        prev_price = closes[-2] if len(closes) > 1 else current_price
        change = current_price - prev_price
        change_pct = (change / prev_price * 100) if prev_price != 0 else 0

        title_text = f"{stock_name} ({stock_code})"
        price_text = f"现价: {current_price:.2f} 涨跌: {change:+.2f} ({change_pct:+.2f}%)"

        self.canvas.create_text(
            self.padding_left, 10,
            text=title_text, fill="#fff", font=("Arial", 12, "bold"), anchor="w",
            tags=("title",)
        )
        self.canvas.create_text(
            self.width - self.padding_right, 10,
            text=price_text,
            fill="#ff4757" if change >= 0 else "#2ed573",
            font=("Arial", 10), anchor="e",
            tags=("title",)
        )

        self.canvas.create_text(
            self.width / 2, self.height - 20,
            text="MA5(黄色)  MA10(蓝色)", fill="#888", font=("Arial", 9),
            tags=("title",)
        )


class DashboardGauge:
    def __init__(self, canvas: tk.Canvas, width: int = 200, height: int = 120):
        self.canvas = canvas
        self.width = width
        self.height = height
        self.center_x = width / 2
        self.center_y = height * 0.7

    def clear(self):
        self.canvas.delete("all")

    def draw_gauge(self, current_assets: float, initial_assets: float = 100000.0):
        self.clear()

        profit = current_assets - initial_assets
        profit_pct = (profit / initial_assets * 100) if initial_assets != 0 else 0

        radius = min(self.width * 0.4, self.height * 0.45)

        start_angle = 180
        end_angle = 0
        total_angle = 180

        self.canvas.create_arc(
            self.center_x - radius, self.center_y - radius,
            self.center_x + radius, self.center_y + radius,
            start=start_angle, extent=total_angle,
            fill="#1a1a2e", outline="#444", width=2
        )

        for i in range(6):
            angle_rad = np.radians(start_angle - i * 30)
            x_outer = self.center_x + radius * np.cos(angle_rad)
            y_outer = self.center_y - radius * np.sin(angle_rad)
            x_inner = self.center_x + (radius - 10) * np.cos(angle_rad)
            y_inner = self.center_y - (radius - 10) * np.sin(angle_rad)
            self.canvas.create_line(x_outer, y_outer, x_inner, y_inner, fill="#666")

            label_x = self.center_x + (radius - 20) * np.cos(angle_rad)
            label_y = self.center_y - (radius - 20) * np.sin(angle_rad)
            if i == 0:
                label_text = "-20%"
            elif i == 5:
                label_text = "+20%"
            else:
                label_text = f"{i * 8 - 20}%"
            self.canvas.create_text(label_x, label_y, text=label_text, fill="#888", font=("Arial", 7))

        max_offset = 0.2
        offset_ratio = max(-1, min(1, profit_pct / 100 / max_offset))
        pointer_angle = start_angle - (offset_ratio + 1) / 2 * total_angle

        pointer_length = radius - 15
        angle_rad = np.radians(pointer_angle)
        pointer_end_x = self.center_x + pointer_length * np.cos(angle_rad)
        pointer_end_y = self.center_y - pointer_length * np.sin(angle_rad)

        pointer_color = "#ff4757" if profit >= 0 else "#2ed573"
        self.canvas.create_line(
            self.center_x, self.center_y, pointer_end_x, pointer_end_y,
            fill=pointer_color, width=2, arrow=tk.LAST
        )
        self.canvas.create_oval(
            self.center_x - 5, self.center_y - 5,
            self.center_x + 5, self.center_y + 5,
            fill=pointer_color, outline=pointer_color
        )

        self.canvas.create_text(
            self.center_x, self.center_y + 25,
            text=f"总资产: {current_assets:,.0f}",
            fill="#fff", font=("Arial", 10, "bold")
        )
        self.canvas.create_text(
            self.center_x, self.center_y + 40,
            text=f"{profit:+.0f} ({profit_pct:+.2f}%)",
            fill=pointer_color, font=("Arial", 9)
        )


class OrderBookPanel:
    def __init__(self, parent, width: int = 250):
        self.frame = ttk.LabelFrame(parent, text="买卖五档", padding=5)
        self.width = width
        self._create_widgets()

    def _create_widgets(self):
        row = 0

        for i in range(5, 0, -1):
            tk.Label(self.frame, text=f"卖{i}", width=4, fg="#2ed573").grid(row=row, column=0, padx=2, pady=1)

            price_label = tk.Label(
                self.frame, text="--", width=10, fg="#2ed573"
            )
            price_label.grid(row=row, column=1, padx=2, pady=1)
            setattr(self, f"ask_{i}_price", price_label)

            volume_label = tk.Label(
                self.frame, text="--", width=12, fg="#888"
            )
            volume_label.grid(row=row, column=2, padx=2, pady=1)
            setattr(self, f"ask_{i}_volume", volume_label)

            row += 1

        separator = tk.Frame(self.frame, height=2, bg="#444")
        separator.grid(row=row, column=0, columnspan=3, sticky="ew", pady=3)
        row += 1

        for i in range(1, 6):
            tk.Label(self.frame, text=f"买{i}", width=4, fg="#ff4757").grid(row=row, column=0, padx=2, pady=1)

            price_label = tk.Label(
                self.frame, text="--", width=10, fg="#ff4757"
            )
            price_label.grid(row=row, column=1, padx=2, pady=1)
            setattr(self, f"bid_{i}_price", price_label)

            volume_label = tk.Label(
                self.frame, text="--", width=12, fg="#888"
            )
            volume_label.grid(row=row, column=2, padx=2, pady=1)
            setattr(self, f"bid_{i}_volume", volume_label)

            row += 1

    def update(self, order_book: Dict[str, Any]):
        bid = order_book.get('bid', [])
        ask = order_book.get('ask', [])

        for i in range(5):
            if i < len(bid):
                price, qty = bid[i]
                getattr(self, f"bid_{i+1}_price").config(text=f"{price:.2f}")
                getattr(self, f"bid_{i+1}_volume").config(text=f"{qty:,}")
            else:
                getattr(self, f"bid_{i+1}_price").config(text="--")
                getattr(self, f"bid_{i+1}_volume").config(text="--")

            if i < len(ask):
                price, qty = ask[i]
                getattr(self, f"ask_{i+1}_price").config(text=f"{price:.2f}")
                getattr(self, f"ask_{i+1}_volume").config(text=f"{qty:,}")
            else:
                getattr(self, f"ask_{i+1}_price").config(text="--")
                getattr(self, f"ask_{i+1}_volume").config(text="--")

    def pack(self, **kwargs):
        self.frame.pack(**kwargs)


class OrderPanel:
    def __init__(self, parent, on_buy=None, on_sell=None):
        self.frame = ttk.LabelFrame(parent, text="订单操作", padding=10)
        self.on_buy = on_buy
        self.on_sell = on_sell
        self._create_widgets()

    def _create_widgets(self):
        frame1 = tk.Frame(self.frame)
        frame1.pack(fill=tk.X, pady=3)
        tk.Label(frame1, text="股票代码:", width=8).pack(side=tk.LEFT)
        self.stock_code_var = tk.StringVar()
        self.stock_code_entry = ttk.Combobox(
            frame1, textvariable=self.stock_code_var, width=15
        )
        self.stock_code_entry.pack(side=tk.LEFT, padx=5)

        frame2 = tk.Frame(self.frame)
        frame2.pack(fill=tk.X, pady=3)
        tk.Label(frame2, text="价格:", width=8).pack(side=tk.LEFT)
        self.price_var = tk.StringVar()
        tk.Entry(frame2, textvariable=self.price_var, width=17).pack(side=tk.LEFT, padx=5)

        frame3 = tk.Frame(self.frame)
        frame3.pack(fill=tk.X, pady=3)
        tk.Label(frame3, text="数量(手):", width=8).pack(side=tk.LEFT)
        self.quantity_var = tk.StringVar()
        tk.Entry(frame3, textvariable=self.quantity_var, width=17).pack(side=tk.LEFT, padx=5)

        frame4 = tk.Frame(self.frame)
        frame4.pack(fill=tk.X, pady=8)
        self.buy_btn = tk.Button(
            frame4, text="买入", bg="#ff4757", fg="white",
            font=("Arial", 10, "bold"), width=10,
            command=self._on_buy
        )
        self.buy_btn.pack(side=tk.LEFT, padx=5)
        self.sell_btn = tk.Button(
            frame4, text="卖出", bg="#2ed573", fg="white",
            font=("Arial", 10, "bold"), width=10,
            command=self._on_sell
        )
        self.sell_btn.pack(side=tk.LEFT, padx=5)

        frame5 = tk.Frame(self.frame)
        frame5.pack(fill=tk.X, pady=3)
        tk.Label(frame5, text="可用资金:", width=8).pack(side=tk.LEFT)
        self.available_cash_label = tk.Label(frame5, text="100,000.00", fg="#fff")
        self.available_cash_label.pack(side=tk.LEFT, padx=5)

        frame6 = tk.Frame(self.frame)
        frame6.pack(fill=tk.X, pady=3)
        tk.Label(frame6, text="可用持仓:", width=8).pack(side=tk.LEFT)
        self.available_position_label = tk.Label(frame6, text="0 股", fg="#fff")
        self.available_position_label.pack(side=tk.LEFT, padx=5)

    def set_stock_list(self, stocks: List[Dict[str, Any]]):
        values = [f"{s['stock_code']} - {s['stock_name']}" for s in stocks]
        self.stock_code_entry['values'] = values
        if values:
            self.stock_code_var.set(values[0])

    def get_stock_code(self) -> str:
        text = self.stock_code_var.get()
        if " - " in text:
            return text.split(" - ")[0]
        return text

    def get_price(self) -> Optional[float]:
        try:
            return float(self.price_var.get())
        except ValueError:
            return None

    def get_quantity(self) -> Optional[int]:
        try:
            return int(self.quantity_var.get()) * 100
        except ValueError:
            return None

    def set_price(self, price: float):
        self.price_var.set(f"{price:.2f}")

    def update_available_cash(self, cash: float):
        self.available_cash_label.config(text=f"{cash:,.2f}")

    def update_available_position(self, qty: int):
        self.available_position_label.config(text=f"{qty} 股")

    def _on_buy(self):
        if self.on_buy:
            self.on_buy()

    def _on_sell(self):
        if self.on_sell:
            self.on_sell()

    def pack(self, **kwargs):
        self.frame.pack(**kwargs)


class PositionPanel:
    def __init__(self, parent):
        self.frame = ttk.LabelFrame(parent, text="我的持仓", padding=5)
        self._create_widgets()

    def _create_widgets(self):
        columns = ("代码", "名称", "数量", "成本", "现价", "市值", "盈亏", "盈亏%")
        self.tree = ttk.Treeview(
            self.frame, columns=columns, show="headings", height=6
        )

        col_widths = [60, 70, 60, 70, 60, 80, 80, 70]
        for col, width in zip(columns, col_widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width, anchor="center")

        scrollbar = ttk.Scrollbar(self.frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def update(self, positions: List[Dict[str, Any]]):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for pos in positions:
            profit_color = "#ff4757" if pos['profit'] >= 0 else "#2ed573"
            self.tree.insert(
                "", tk.END,
                values=(
                    pos['stock_code'],
                    pos['stock_name'],
                    pos['quantity'],
                    f"{pos['avg_cost']:.2f}",
                    f"{pos['current_price']:.2f}",
                    f"{pos['market_value']:,.0f}",
                    f"{pos['profit']:+,.0f}",
                    f"{pos['profit_percent']:+.2f}%"
                ),
                tags=("profit" if pos['profit'] >= 0 else "loss",)
            )

        self.tree.tag_configure("profit", foreground="#ff4757")
        self.tree.tag_configure("loss", foreground="#2ed573")

    def pack(self, **kwargs):
        self.frame.pack(**kwargs)


class NewsPopup:
    def __init__(self, parent):
        self.parent = parent
        self.window: Optional[tk.Toplevel] = None

    def show(self, title: str, content: str, offset: float):
        if self.window:
            try:
                self.window.destroy()
            except:
                pass

        self.window = tk.Toplevel(self.parent)
        self.window.title("突发新闻")
        self.window.geometry("400x200")
        self.window.transient(self.parent)
        self.window.grab_set()

        bg_color = "#ff4757" if offset >= 0 else "#2ed573"

        title_label = tk.Label(
            self.window, text=title,
            font=("Arial", 12, "bold"),
            bg=bg_color, fg="white",
            padx=10, pady=10
        )
        title_label.pack(fill=tk.X)

        content_label = tk.Label(
            self.window, text=content,
            font=("Arial", 10),
            wraplength=360, justify=tk.LEFT,
            padx=20, pady=15
        )
        content_label.pack(fill=tk.BOTH, expand=True)

        effect_text = f"影响: {'利好' if offset >= 0 else '利空'} (价格偏移 {offset*100:+.1f}%)"
        effect_label = tk.Label(
            self.window, text=effect_text,
            font=("Arial", 9),
            fg=bg_color,
            padx=10, pady=5
        )
        effect_label.pack()

        tk.Button(
            self.window, text="确定",
            command=self.window.destroy,
            width=10
        ).pack(pady=10)

        self.window.update_idletasks()
        x = self.parent.winfo_x() + (self.parent.winfo_width() - self.window.winfo_width()) // 2
        y = self.parent.winfo_y() + (self.parent.winfo_height() - self.window.winfo_height()) // 2
        self.window.geometry(f"+{x}+{y}")

    def close(self):
        if self.window:
            try:
                self.window.destroy()
            except:
                pass
            self.window = None
