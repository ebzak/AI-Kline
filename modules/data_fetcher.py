import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta


class StockDataFetcher:
    """
    Saudi Tadawul (TASI) stock data fetcher using yfinance.
    Drop-in replacement for the original AKShare StockDataFetcher.
    """

    def __init__(self):
        self.today = datetime.now().strftime('%Y-%m-%d')

    def _normalize_code(self, stock_code):
        """Convert 4-digit Tadawul codes (e.g. '2222') to Yahoo Finance format ('2222.SR')."""
        code = str(stock_code).strip().upper()
        if code.endswith('.SR'):
            return code
        if code.isdigit():
            return f"{code}.SR"
        return code

    def fetch_stock_data(self, stock_code, period='1年'):
        """
        Fetch historical daily K-line data for a Tadawul stock.
        Supports both Chinese period labels and English shortcuts (e.g. '1y', '6mo').
        """
        symbol = self._normalize_code(stock_code)

        # Map period to start date (accepts both original Chinese labels and English)
        days_map = {
            '1年': 365, '1y': 365,
            '6个月': 183, '6mo': 183,
            '3个月': 91, '3mo': 91,
            '1个月': 30, '1mo': 30,
            '1周': 7, '1w': 7, '5d': 7,
        }
        days = days_map.get(str(period).strip(), 365)
        start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')

        try:
            ticker = yf.Ticker(symbol)
            stock_data = ticker.history(start=start_date, end=self.today, interval="1d", auto_adjust=True)

            if stock_data.empty:
                print(f"No data found for Tadawul symbol: {symbol}")
                return pd.DataFrame()

            stock_data = stock_data.reset_index()
            stock_data.rename(columns={
                'Date': 'date',
                'Open': 'open',
                'Close': 'close',
                'High': 'high',
                'Low': 'low',
                'Volume': 'volume',
            }, inplace=True)

            # Remove timezone so matplotlib/plotly charts render cleanly
            stock_data['date'] = pd.to_datetime(stock_data['date']).dt.tz_localize(None)

            # Compute the extra columns the original AKShare output included
            stock_data['amount'] = stock_data['close'] * stock_data['volume']
            prev_close = stock_data['close'].shift(1)
            stock_data['change'] = stock_data['close'] - prev_close
            stock_data['pct_change'] = (stock_data['change'] / prev_close) * 100
            stock_data['amplitude'] = ((stock_data['high'] - stock_data['low']) / prev_close) * 100
            stock_data['turnover'] = 0.0

            stock_data = stock_data[[
                'date', 'open', 'close', 'high', 'low', 'volume',
                'amount', 'amplitude', 'pct_change', 'change', 'turnover'
            ]].fillna(0)

            return stock_data

        except Exception as e:
            print(f"Error fetching stock data for {symbol}: {e}")
            return pd.DataFrame()

    def fetch_financial_data(self, stock_code):
        """
        Fetch basic company info and key financial metrics for a Tadawul stock.
        Keeps the original dictionary structure ('基本信息', '关键指标').
        """
        symbol = self._normalize_code(stock_code)
        financial_data = {}

        try:
            info = yf.Ticker(symbol).info or {}

            if info:
                financial_data['基本信息'] = {
                    'Symbol': symbol,
                    'Name': info.get('longName') or info.get('shortName', symbol),
                    'Sector': info.get('sector', 'N/A'),
                    'Industry': info.get('industry', 'N/A'),
                    'Currency': info.get('currency', 'SAR'),
                    'Current Price': info.get('currentPrice') or info.get('regularMarketPrice', 'N/A'),
                    'Market Cap': info.get('marketCap', 'N/A'),
                    '52W High': info.get('fiftyTwoWeekHigh', 'N/A'),
                    '52W Low': info.get('fiftyTwoWeekLow', 'N/A'),
                }

                financial_data['关键指标'] = {
                    'Trailing P/E': info.get('trailingPE', 'N/A'),
                    'Forward P/E': info.get('forwardPE', 'N/A'),
                    'Price to Book': info.get('priceToBook', 'N/A'),
                    'Dividend Yield': info.get('dividendYield', 'N/A'),
                    'EPS (TTM)': info.get('trailingEps', 'N/A'),
                    'ROE': info.get('returnOnEquity', 'N/A'),
                    'Profit Margin': info.get('profitMargins', 'N/A'),
                    'Debt to Equity': info.get('debtToEquity', 'N/A'),
                    'Revenue Growth': info.get('revenueGrowth', 'N/A'),
                }

            return financial_data

        except Exception as e:
            print(f"Error fetching financial data for {symbol}: {e}")
            return financial_data

    def fetch_news_data(self, stock_code, max_items=10):
        """
        Fetch recent news for a Tadawul stock.
        Returns list of dicts with keys: 'title', 'date', 'content'.
        """
        symbol = self._normalize_code(stock_code)
        news_list = []

        try:
            news_items = yf.Ticker(symbol).news or []
            for item in news_items[:max_items]:
                content = item.get('content', {}) if isinstance(item.get('content'), dict) else {}
                title = item.get('title') or content.get('title', '')
                pub_date = item.get('providerPublishTime') or content.get('pubDate', '')

                if isinstance(pub_date, (int, float)):
                    pub_date = datetime.fromtimestamp(pub_date).strftime('%Y-%m-%d %H:%M:%S')

                summary = content.get('summary') or item.get('publisher', '')

                if title:
                    news_list.append({
                        'title': title,
                        'date': str(pub_date),
                        'content': summary,
                    })

            return news_list

        except Exception as e:
            print(f"Error fetching news data for {symbol}: {e}")
            return news_list
