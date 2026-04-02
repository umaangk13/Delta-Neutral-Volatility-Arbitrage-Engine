import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime
import sys
import os

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from math_model.bsm import calculate_greeks

class OptionPosition:
    def __init__(self, symbol: str, strike: float, expiration: str, option_type: str, quantity: int, entry_price: float):
        self.symbol = symbol
        self.strike = strike
        self.expiration = expiration
        self.option_type = option_type # 'call' or 'put'
        self.quantity = quantity # Positive for Long, Negative for Short
        self.entry_price = entry_price
        
    def get_current_value(self, current_price: float) -> float:
        return self.quantity * current_price * 100 # Assuming 100 multiplier

    def get_greeks(self, S: float, T: float, r: float, sigma: float) -> Dict[str, float]:
        """Calculates Greeks for the TOTAL position (scaled by quantity)."""
        unit_greeks = calculate_greeks(S, self.strike, T, r, sigma, self.option_type)
        return {k: v * self.quantity * 100 for k, v in unit_greeks.items()}

class Portfolio:
    def __init__(self, initial_capital: float = 100000.0):
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.stock_positions: Dict[str, int] = {} # {ticker: quantity}
        self.option_positions: List[OptionPosition] = []
        self.history = []
        self.total_transaction_costs = 0.0

    def log_trade(self, date: datetime, action: str, symbol: str, price: float, quantity: int, cost: float, tx_cost: float = 0.0):
        self.history.append({
            'date': date,
            'action': action,
            'symbol': symbol,
            'price': price,
            'quantity': quantity,
            'cost': cost,
            'transaction_cost': tx_cost,
            'cash_after': self.cash
        })

    def buy_stock(self, date: datetime, ticker: str, price: float, quantity: int):
        cost = price * quantity
        fee = quantity * 0.01 # $0.01 per share slippage/fee
        
        if self.cash < cost + fee:
            print(f"WARNING: Insufficient cash to buy {quantity} {ticker}. Adjusting.")
            pass 
        
        self.cash -= (cost + fee)
        self.total_transaction_costs += fee
        self.stock_positions[ticker] = self.stock_positions.get(ticker, 0) + quantity
        self.log_trade(date, "BUY_STOCK", ticker, price, quantity, cost, fee)

    def sell_stock(self, date: datetime, ticker: str, price: float, quantity: int):
        revenue = price * quantity
        fee = quantity * 0.01 # $0.01 per share
        
        self.cash += (revenue - fee)
        self.total_transaction_costs += fee
        self.stock_positions[ticker] = self.stock_positions.get(ticker, 0) - quantity
        self.log_trade(date, "SELL_STOCK", ticker, price, quantity, -revenue, fee)

    def add_option_position(self, date: datetime, position: OptionPosition):
        cost = position.quantity * position.entry_price * 100
        # Fee: $0.65 per contract. Quantity is number of contracts.
        # Note: position.quantity can be negative for short.
        fee = abs(position.quantity) * 0.65
        
        self.cash -= (cost + fee)
        self.total_transaction_costs += fee
        
        self.option_positions.append(position)
        action = "BUY_OPTION" if position.quantity > 0 else "SELL_OPTION"
        self.log_trade(date, action, f"{position.symbol} {position.expiration} {position.strike}{position.option_type}", position.entry_price, position.quantity, cost, fee)

    def close_option_position(self, date: datetime, position: OptionPosition, current_price: float):
        revenue = position.quantity * current_price * 100
        fee = abs(position.quantity) * 0.65
        
        self.cash += (revenue - fee)
        self.total_transaction_costs += fee
        
        self.option_positions.remove(position)
        action = "SELL_CLOSE" if position.quantity > 0 else "BUY_CLOSE"
        self.log_trade(date, action, f"{position.symbol} {position.expiration}", current_price, -position.quantity, -revenue, fee)

    def get_net_delta(self, S: float, T: float, r: float, sigma: float) -> float:
        """
        Calculates the Net Delta of the entire portfolio.
        Net Delta = Delta_Stock + Delta_Options
        """
        # Stock Delta is simply 1.0 per share
        stock_delta = sum(qty for qty in self.stock_positions.values())
        
        # Option Delta
        option_delta = 0.0
        for pos in self.option_positions:
            greeks = pos.get_greeks(S, T, r, sigma)
            option_delta += greeks['delta']
            
        return stock_delta + option_delta

    def get_total_value(self, current_stock_price: float, current_option_prices: Dict[OptionPosition, float]) -> float:
        stock_value = sum(qty * current_stock_price for qty in self.stock_positions.values())
        option_value = sum(pos.get_current_value(price) for pos, price in current_option_prices.items())
        return self.cash + stock_value + option_value
