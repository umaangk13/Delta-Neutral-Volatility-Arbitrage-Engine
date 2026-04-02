import yfinance as yf
import pandas as pd
from typing import Tuple, List, Optional
from datetime import datetime

class MarketData:
    def __init__(self, ticker: str):
        """
        Initializes the MarketData fetcher with a specific ticker symbol.
        
        Args:
            ticker (str): The ticker symbol (e.g., "SPY", "^GSPC").
        """
        self.ticker_symbol = ticker
        self.ticker = yf.Ticker(ticker)

    def get_spot_price(self) -> float:
        """Returns the current spot price."""
        # Fast retrieval for current price
        try:
             # Try fast info first
            price = self.ticker.fast_info.last_price
            if price is None:
                raise ValueError
            return price
        except:
             # Fallback to history
            return self.ticker.history(period="1d")['Close'].iloc[-1]

    def get_spot_history(self, period: str = "1y", interval: str = "1d") -> pd.DataFrame:
        """
        Fetches historical spot price data.

        Args:
            period (str): Data period (e.g., "1y", "1mo").
            interval (str): Data interval (e.g., "1d", "1h").

        Returns:
            pd.DataFrame: OHLCV data.
        """
        return self.ticker.history(period=period, interval=interval)

    def get_option_dates(self) -> Tuple[str, ...]:
        """Returns available option expiration dates."""
        return self.ticker.options

    def get_chain(self, expiration_date: Optional[str] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Fetches the option chain for a specific expiration date.
        
        Args:
            expiration_date (str): Date string 'YYYY-MM-DD'. If None, uses the nearest expiration.

        Returns:
            Tuple[pd.DataFrame, pd.DataFrame]: (calls, puts) DataFrames.
        """
        if expiration_date is None:
            dates = self.get_option_dates()
            if not dates:
                raise ValueError(f"No option dates found for {self.ticker_symbol}")
            expiration_date = dates[0]
            
        opt = self.ticker.option_chain(expiration_date)
        calls = opt.calls
        puts = opt.puts
        
        # Add metadata
        calls['expirationDate'] = expiration_date
        puts['expirationDate'] = expiration_date
        
        # Calculate approximate mid-price for reference
        calls['midPrice'] = (calls['bid'] + calls['ask']) / 2
        puts['midPrice'] = (puts['bid'] + puts['ask']) / 2
        
        return calls, puts

    def get_all_chains(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Fetches option chains for ALL available expiration dates.
        Warning: This might be slow and API-intensive.
        
        Returns:
            Tuple[pd.DataFrame, pd.DataFrame]: Concatenated (calls, puts) DataFrames.
        """
        all_calls = []
        all_puts = []
        
        dates = self.get_option_dates()
        print(f"Fetching chains for {len(dates)} expirations...")
        
        for date in dates:
            try:
                c, p = self.get_chain(date)
                all_calls.append(c)
                all_puts.append(p)
            except Exception as e:
                print(f"Failed to fetch {date}: {e}")
                
        if not all_calls:
             return pd.DataFrame(), pd.DataFrame()

        return pd.concat(all_calls, ignore_index=True), pd.concat(all_puts, ignore_index=True)
