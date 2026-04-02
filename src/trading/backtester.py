import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Optional
import sys
import os

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from data.ingestion import MarketData
from math_model.bsm import price_option, calculate_greeks, implied_volatility
from trading.portfolio import Portfolio, OptionPosition

class BacktestEngine:
    def __init__(self, ticker: str, start_date: str, end_date: str, initial_capital: float = 100000.0, use_trend_filter: bool = False):
        self.ticker = ticker
        self.market_data = MarketData(ticker)
        self.portfolio = Portfolio(initial_capital)
        self.start_date = pd.to_datetime(start_date)
        self.end_date = pd.to_datetime(end_date)
        self.use_trend_filter = use_trend_filter
        
        # Strategy Parameters
        self.target_delta = 0.0
        self.delta_threshold = 0.1 # Hedge if abs(delta) > 0.1
        self.trade_size = 1 # Number of straddles
        self.days_to_expiry_entry = 30 # Target ~30 DTE options
        self.risk_free_rate = 0.04 # Approximate risk-free rate
        
        # P&L Attribution
        self.cumulative_theta = 0.0
        
    def run(self):
        """Runs the historical backtest."""
        print(f"Starting Backtest for {self.ticker} from {self.start_date.date()} to {self.end_date.date()} (Filter={self.use_trend_filter})...")
        
        # Fetch historical spot data
        history = self.market_data.get_spot_history(period="5y") # Ensure enough buffer
        
        # Calculate Indicators (before filtering for simulation period to have valid values at start)
        sma_50 = history['Close'].rolling(window=50).mean()
        
        # Helper: timezone-naive comparison
        if history.index.tz is not None:
            history.index = history.index.tz_localize(None)
            sma_50.index = sma_50.index.tz_localize(None)
            
        history = history[(history.index >= self.start_date) & (history.index <= self.end_date)]
        
        if history.empty:
            print("No historical data found for the specified period.")
            return {}

        for date, row in history.iterrows():
            current_sma = sma_50.loc[date] if date in sma_50.index else None
            self.process_day(date, row['Close'], current_sma)
            
        return self.generate_report()

    # ... (process_day, open_short_straddle, hedge_portfolio remain unchanged) ...

    def generate_report(self):
        """Calculates and returns performance metrics."""
        history_df = pd.DataFrame(self.portfolio.history)
        if history_df.empty:
            print("No trades executed.")
            return {
                "initial_capital": self.portfolio.initial_capital,
                "final_cash": self.portfolio.cash,
                "total_pnl": 0.0,
                "return_pct": 0.0,
                "total_trades": 0,
                "theta_pnl": 0.0,
                "transaction_costs": 0.0,
                "directional_pnl": 0.0
            }

        final_cash = self.portfolio.cash
        total_pnl = final_cash - self.portfolio.initial_capital
        return_pct = (total_pnl / self.portfolio.initial_capital) * 100
        
        # Attribution
        total_costs = self.portfolio.total_transaction_costs
        # Theta P&L (approximate cumulative theta exposure)
        theta_pnl = self.cumulative_theta
        # Residual (Delta/Gamma/Vega + Unexplained) = Total P&L - (Theta - Costs)
        # Wait: Total P&L = Theta_PnL + Directional_PnL - Costs
        # So Directional_PnL = Total P&L - Theta_PnL + Costs
        directional_pnl = total_pnl - theta_pnl + total_costs
        
        print("\n--- Backtest Report ---")
        print(f"Final Cash: ${final_cash:,.2f}")
        print(f"Total P&L: ${total_pnl:,.2f}")
        print(f"Total Trades: {len(history_df)}")
        
        print("\n--- P&L Attribution ---")
        print(f"Theta Collected: ${theta_pnl:,.2f}")
        print(f"Transaction Costs: -${total_costs:,.2f}")
        print(f"Delta/Gamma/Vega P&L: ${directional_pnl:,.2f}")
        
        # Save trade log
        suffix = "_filtered" if self.use_trend_filter else ""
        filename = f"backtest_trades_{self.start_date.year}{suffix}.csv"
        history_df.to_csv(filename, index=False)
        print(f"Trade log saved to '{filename}'.")
        
        return {
            "initial_capital": self.portfolio.initial_capital,
            "final_cash": final_cash,
            "total_pnl": total_pnl,
            "return_pct": return_pct,
            "total_trades": len(history_df),
            "theta_pnl": theta_pnl,
            "transaction_costs": total_costs,
            "directional_pnl": directional_pnl
        }

    def process_day(self, date: datetime, spot_price: float, current_sma: Optional[float] = None):
        """Daily logic: Mark-to-Market, Check Expiry, Strategy Logic, Delta Hedge."""
        
        # 1. Check Expiry / Close Positions
        # In a real backtest with full option chains, we'd check if options expired.
        # Since we are simulating with limited historical option data (using BSM to price proxy options),
        # we will manually close positions if they are too close to expiry (e.g., 1 day).
        positions_to_remove = []
        for pos in self.portfolio.option_positions:
            expiry = pd.to_datetime(pos.expiration)
            if (expiry - date).days <= 1:
                # Close position
                # Price it using BSM with current spot
                T = 1/365.0
                # Estimate IV (simplified: constant or simple surface proxy)
                sigma = 0.2 # Placeholder: In real engine, fetch based on VIX or simple vol estimator
                price = price_option(spot_price, pos.strike, T, self.risk_free_rate, sigma, pos.option_type)
                
                self.portfolio.close_option_position(date, pos, price)
                positions_to_remove.append(pos)
        
        # 2. Strategy Logic: Open Short Straddle if no positions
        if not self.portfolio.option_positions:
            # Check Trend Filter
            is_trending = False
            if self.use_trend_filter and current_sma:
                # If price is > 5% away from SMA, consider it trending too hard
                deviation = abs(spot_price - current_sma) / current_sma
                if deviation > 0.05:
                    is_trending = True
            
            if is_trending:
                # print(f"{date.date()} TREND FILTER: Price {spot_price:.2f} vs SMA {current_sma:.2f}. Skipping Trade.")
                pass
            else:
                self.open_short_straddle(date, spot_price)
            
        # 3. Delta Hedge
        self.hedge_portfolio(date, spot_price)
        
        # 4. Record Daily Stats (Mark-to-Market)
        # We need to price all open options to get PV and calculate Theta
        current_option_prices = {}
        daily_theta = 0.0
        
        for pos in self.portfolio.option_positions:
            expiry = pd.to_datetime(pos.expiration)
            T = (expiry - date).days / 365.0
            sigma = 0.2 # Placeholder IV
            
            # Get Price
            price = price_option(spot_price, pos.strike, T, self.risk_free_rate, sigma, pos.option_type)
            current_option_prices[pos] = price
            
            # Get Theta for Attribution
            # T must be positive for Greeks
            T_greeks = max(T, 0.0001)
            greeks = pos.get_greeks(spot_price, T_greeks, self.risk_free_rate, sigma)
            daily_theta += greeks['theta']
            
        self.cumulative_theta += daily_theta
        
        total_val = self.portfolio.get_total_value(spot_price, current_option_prices)
        # print(f"{date.date()}: PV=${total_val:,.2f} Spot=${spot_price:.2f}")

    def open_short_straddle(self, date: datetime, spot_price: float):
        """Sells ATM Call and Put."""
        # Find expiry ~30 days away
        target_expiry = date + timedelta(days=self.days_to_expiry_entry)
        expiration_str = target_expiry.strftime('%Y-%m-%d')
        
        # ATM Strike
        strike = round(spot_price, 0) # Round to nearest integer strike
        
        # Pricing parameters
        T = self.days_to_expiry_entry / 365.0
        sigma = 0.2 # IV assumption for entry
        
        call_price = price_option(spot_price, strike, T, self.risk_free_rate, sigma, 'call')
        put_price = price_option(spot_price, strike, T, self.risk_free_rate, sigma, 'put')
        
        # Create Positions (Short = Negative Quantity)
        call_pos = OptionPosition(self.ticker, strike, expiration_str, 'call', -self.trade_size, call_price)
        put_pos = OptionPosition(self.ticker, strike, expiration_str, 'put', -self.trade_size, put_price)
        
        self.portfolio.add_option_position(date, call_pos)
        self.portfolio.add_option_position(date, put_pos)
        
        print(f"{date.date()} OPEN STRADDLE: Strike {strike} @ Call ${call_price:.2f} / Put ${put_price:.2f}")

    def hedge_portfolio(self, date: datetime, spot_price: float):
        """Adjusts stock position to make Net Delta zero."""
        # Calculate Net Delta
        # Need T and Sigma for existing options
        T_proxy = 0.0 # Will calculate per position
        sigma_proxy = 0.2
        
        # We need to pass the specifics to get_net_delta, but current method signature is simple.
        # Let's iterate manually or update portfolio method. Portfolio.get_net_delta computes sum.
        # But it requires scalar T. Each option has different T in reality.
        # Let's refine Portfolio or do it here. 
        # For this MVP, let's calculate here by iterating.
        
        net_delta = 0.0
        
        # Stock Delta
        stock_qty = sum(self.portfolio.stock_positions.values())
        net_delta += stock_qty
        
        # Option Delta
        for pos in self.portfolio.option_positions:
            expiry = pd.to_datetime(pos.expiration)
            T = max((expiry - date).days / 365.0, 0.0001)
            greeks = pos.get_greeks(spot_price, T, self.risk_free_rate, sigma_proxy)
            net_delta += greeks['delta'] # scaled by quantity
            
        # Hedge Logic
        if abs(net_delta) > self.delta_threshold:
            # We need to buy/sell stock to negate delta
            # Target Delta = 0
            # Current + Hedge_Qty * 1 = 0  => Hedge_Qty = -Current
            hedge_qty = -int(round(net_delta))
            
            if hedge_qty != 0:
                if hedge_qty > 0:
                    self.portfolio.buy_stock(date, self.ticker, spot_price, hedge_qty)
                else:
                    self.portfolio.sell_stock(date, self.ticker, spot_price, abs(hedge_qty))
                
                print(f"{date.date()} HEDGE: Net Delta {net_delta:.2f} -> Traded {hedge_qty} shares.")

    def generate_report(self):
        """Calculates and returns performance metrics."""
        history_df = pd.DataFrame(self.portfolio.history)
        if history_df.empty:
            print("No trades executed.")
            return {
                "initial_capital": self.portfolio.initial_capital,
                "final_cash": self.portfolio.cash,
                "total_pnl": 0.0,
                "return_pct": 0.0,
                "total_trades": 0,
                "theta_pnl": 0.0,
                "transaction_costs": 0.0,
                "directional_pnl": 0.0
            }

        final_cash = self.portfolio.cash
        total_pnl = final_cash - self.portfolio.initial_capital
        return_pct = (total_pnl / self.portfolio.initial_capital) * 100
        
        # Attribution
        total_costs = self.portfolio.total_transaction_costs
        theta_pnl = self.cumulative_theta
        directional_pnl = total_pnl - theta_pnl + total_costs
        
        print("\n--- Backtest Report ---")
        print(f"Final Cash: ${final_cash:,.2f}")
        print(f"Total P&L: ${total_pnl:,.2f}")
        print(f"Total Trades: {len(history_df)}")
        
        # Save trade log
        filename = f"backtest_trades_{self.start_date.year}.csv"
        history_df.to_csv(filename, index=False)
        print(f"Trade log saved to '{filename}'.")
        
        return {
            "initial_capital": self.portfolio.initial_capital,
            "final_cash": final_cash,
            "total_pnl": total_pnl,
            "return_pct": return_pct,
            "total_trades": len(history_df),
            "theta_pnl": theta_pnl,
            "transaction_costs": total_costs,
            "directional_pnl": directional_pnl
        }

if __name__ == "__main__":
    # Example Run
    engine = BacktestEngine("SPY", "2023-01-01", "2023-06-01")
    engine.run()
