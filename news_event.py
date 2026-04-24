import random
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timedelta


class NewsEvent:
    def __init__(self, title: str, content: str, target_type: str, target_value: str,
                 price_offset: float, duration: int = 20):
        self.title = title
        self.content = content
        self.target_type = target_type
        self.target_value = target_value
        self.price_offset = price_offset
        self.duration = duration
        self.trigger_time: Optional[datetime] = None


class NewsEventManager:
    NEWS_POOL = [
        NewsEvent("央行宣布降息", "央行下调基准利率25个基点，利好股市整体", "market", "", 0.03),
        NewsEvent("央行加息预警", "市场预期央行将在近期加息，利空股市", "market", "", -0.025),
        NewsEvent("白酒行业利好政策", "政府出台促进消费政策，白酒板块受提振", "industry", "白酒", 0.04),
        NewsEvent("白酒消费税上调", "财政部宣布上调白酒消费税税率", "industry", "白酒", -0.05),
        NewsEvent("新能源补贴延续", "新能源汽车购置补贴政策延续执行", "industry", "新能源", 0.045),
        NewsEvent("新能源车销量下滑", "最新数据显示新能源车销量环比下降", "industry", "新能源", -0.035),
        NewsEvent("银行降准释放流动性", "央行宣布降准，金融板块受益", "industry", "金融", 0.03),
        NewsEvent("银行不良率上升", "监管数据显示银行不良贷款率有所上升", "industry", "金融", -0.03),
        NewsEvent("家电下乡政策重启", "新一轮家电下乡政策启动，刺激家电消费", "industry", "家电", 0.035),
        NewsEvent("原材料价格上涨", "家电行业主要原材料价格持续走高", "industry", "家电", -0.025),
        NewsEvent("贵州茅台财报预警", "贵州茅台预计季度利润低于市场预期", "stock", "600519", -0.06),
        NewsEvent("比亚迪新车型热销", "比亚迪新款车型预售订单超预期", "stock", "002594", 0.05),
        NewsEvent("宁德时代重大合同", "宁德时代与海外车企签订大额供应合同", "stock", "300750", 0.045),
        NewsEvent("中国平安投资亏损", "中国平安披露部分投资项目出现浮亏", "stock", "601318", -0.04),
        NewsEvent("格力电器股权激励", "格力电器推出员工持股计划，绑定核心团队", "stock", "000651", 0.03),
        NewsEvent("突发地缘政治事件", "全球市场风险偏好下降，避险情绪升温", "market", "", -0.02),
        NewsEvent("外资大幅流入", "北向资金单日净买入创历史新高", "market", "", 0.025),
        NewsEvent("IPO加速发行", "监管层加快IPO审核节奏，市场资金承压", "market", "", -0.015),
    ]

    def __init__(self, market_generator, callback: Optional[Callable] = None):
        self.market_generator = market_generator
        self.news_callback = callback
        self.active_events: List[NewsEvent] = []
        self.current_event: Optional[NewsEvent] = None
        self.event_expire_time: Optional[datetime] = None

    def get_random_news(self) -> NewsEvent:
        return random.choice(self.NEWS_POOL)

    def trigger_random_event(self) -> Optional[NewsEvent]:
        if self.current_event and self.event_expire_time:
            if datetime.now() < self.event_expire_time:
                return None

        if self.current_event:
            self.clear_event_effect()

        event = self.get_random_news()
        event.trigger_time = datetime.now()
        self.current_event = event
        self.event_expire_time = datetime.now() + timedelta(seconds=event.duration)

        self.apply_event_effect(event)

        if self.news_callback:
            self.news_callback(event)

        return event

    def apply_event_effect(self, event: NewsEvent):
        stocks = self.market_generator.stocks

        if event.target_type == "market":
            for code in stocks:
                current_offset = self.market_generator.get_price_offset(code)
                new_offset = max(-0.10, min(0.10, current_offset + event.price_offset))
                self.market_generator.set_price_offset(code, new_offset)
        elif event.target_type == "industry":
            for code, stock in stocks.items():
                if stock['industry'] == event.target_value:
                    current_offset = self.market_generator.get_price_offset(code)
                    new_offset = max(-0.10, min(0.10, current_offset + event.price_offset))
                    self.market_generator.set_price_offset(code, new_offset)
        elif event.target_type == "stock":
            code = event.target_value
            if code in stocks:
                current_offset = self.market_generator.get_price_offset(code)
                new_offset = max(-0.10, min(0.10, current_offset + event.price_offset))
                self.market_generator.set_price_offset(code, new_offset)

    def clear_event_effect(self):
        if not self.current_event:
            return

        event = self.current_event
        stocks = self.market_generator.stocks

        if event.target_type == "market":
            for code in stocks:
                current_offset = self.market_generator.get_price_offset(code)
                self.market_generator.set_price_offset(code, current_offset - event.price_offset)
        elif event.target_type == "industry":
            for code, stock in stocks.items():
                if stock['industry'] == event.target_value:
                    current_offset = self.market_generator.get_price_offset(code)
                    self.market_generator.set_price_offset(code, current_offset - event.price_offset)
        elif event.target_type == "stock":
            code = event.target_value
            if code in stocks:
                current_offset = self.market_generator.get_price_offset(code)
                self.market_generator.set_price_offset(code, current_offset - event.price_offset)

        self.current_event = None
        self.event_expire_time = None

    def check_event_expired(self) -> bool:
        if self.current_event and self.event_expire_time:
            if datetime.now() >= self.event_expire_time:
                self.clear_event_effect()
                return True
        return False

    def get_next_trigger_interval(self) -> float:
        return random.uniform(30, 90)

    def has_active_event(self) -> bool:
        return self.current_event is not None

    def get_remaining_duration(self) -> Optional[int]:
        if self.current_event and self.event_expire_time:
            remaining = (self.event_expire_time - datetime.now()).total_seconds()
            return max(0, int(remaining))
        return None
