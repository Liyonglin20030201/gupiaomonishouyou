import pandas as pd
import numpy as np
from typing import Optional, Dict, Any, Tuple


class TechnicalIndicators:
    @staticmethod
    def calculate_ma(prices: pd.Series, period: int) -> pd.Series:
        return prices.rolling(window=period).mean()

    @staticmethod
    def calculate_ma5(prices: pd.Series) -> pd.Series:
        return TechnicalIndicators.calculate_ma(prices, 5)

    @staticmethod
    def calculate_ma10(prices: pd.Series) -> pd.Series:
        return TechnicalIndicators.calculate_ma(prices, 10)

    @staticmethod
    def get_kline_with_ma(df: pd.DataFrame) -> pd.DataFrame:
        if df.empty or 'close' not in df.columns:
            return df

        result = df.copy()
        result['ma5'] = TechnicalIndicators.calculate_ma5(result['close'])
        result['ma10'] = TechnicalIndicators.calculate_ma10(result['close'])
        return result

    @staticmethod
    def prepare_chart_data(df: pd.DataFrame, max_points: int = 30) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        if df.empty:
            return np.array([]), np.array([]), np.array([]), np.array([]), np.array([]), np.array([])

        df = TechnicalIndicators.get_kline_with_ma(df)
        df = df.tail(max_points).reset_index(drop=True)

        opens = df['open'].values if 'open' in df.columns else np.array([])
        highs = df['high'].values if 'high' in df.columns else np.array([])
        lows = df['low'].values if 'low' in df.columns else np.array([])
        closes = df['close'].values if 'close' in df.columns else np.array([])
        ma5 = df['ma5'].values if 'ma5' in df.columns else np.array([])
        ma10 = df['ma10'].values if 'ma10' in df.columns else np.array([])

        return opens, highs, lows, closes, ma5, ma10

    @staticmethod
    def get_latest_ma_values(df: pd.DataFrame) -> Dict[str, Optional[float]]:
        if df.empty:
            return {'ma5': None, 'ma10': None}

        df = TechnicalIndicators.get_kline_with_ma(df)
        if df.empty:
            return {'ma5': None, 'ma10': None}

        last_row = df.iloc[-1]
        return {
            'ma5': round(last_row['ma5'], 2) if pd.notna(last_row.get('ma5')) else None,
            'ma10': round(last_row['ma10'], 2) if pd.notna(last_row.get('ma10')) else None
        }
