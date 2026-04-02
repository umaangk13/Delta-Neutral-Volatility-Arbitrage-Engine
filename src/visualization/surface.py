import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime
from typing import List, Optional
import sys
import os

# Ensure src is in path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from data.ingestion import MarketData
from math_model.bsm import implied_volatility

class VolSurfacePlotter:
    def __init__(self, ticker: str):
        self.ticker = ticker
        self.market_data = MarketData(ticker)
        
    def fetch_surface_data(self) -> pd.DataFrame:
        """
        Fetches, filters, and prepares data for the volatility surface.
        Aggregates calls from all available expirations.
        """
        print(f"Fetching option chains for {self.ticker}...")
        calls, _ = self.market_data.get_all_chains()
        
        if calls.empty:
            print("No data found.")
            return pd.DataFrame()

        # Current spot price
        S = self.market_data.get_spot_price()
        
        # Calculate Time to Maturity (T)
        today = datetime.now()
        calls['expirationDate'] = pd.to_datetime(calls['expirationDate'])
        calls['daysToExpiration'] = (calls['expirationDate'] - today).dt.days
        calls['T'] = calls['daysToExpiration'] / 365.0
        
        # Filter out expired or invalid options
        calls = calls[calls['T'] > 0.002] # At least ~1 day
        
        # Calculate Moneyness (Strike / Spot)
        # We generally want to center around ATM (1.0)
        calls['moneyness'] = calls['strike'] / S
        
        # Filter for liquid / relevant range (e.g. 0.8 to 1.2 moneyness)
        # and non-zero IVs
        calls = calls[
            (calls['moneyness'] > 0.7) & 
            (calls['moneyness'] < 1.3) & 
            (calls['impliedVolatility'] > 0.01)
        ]
        
        print(f"Processed {len(calls)} data points for surface.")
        return calls[['strike', 'T', 'moneyness', 'impliedVolatility']]

    def plot_surface(self, data: pd.DataFrame, title: Optional[str] = None, save_path: Optional[str] = None):
        """
        Generates a 3D Volatility Surface plot.
        X: Moneyness
        Y: Time to Maturity (Years)
        Z: Implied Volatility

        Args:
            data (pd.DataFrame): Surface data with moneyness, T, impliedVolatility columns.
            title (str, optional): Plot title.
            save_path (str, optional): Path to save the plot as a PNG image.
        """
        if data.empty:
            print("No data to plot.")
            return

        if title is None:
            title = f"Implied Volatility Surface: {self.ticker}"

        # Create the 3D Scatter plot (using Scatter3d for actual data points)
        # For a smooth surface, we would need to interpolate (griddata). 
        # For now, points + simple mesh is good.
        
        fig = go.Figure(data=[go.Scatter3d(
            x=data['moneyness'],
            y=data['T'],
            z=data['impliedVolatility'],
            mode='markers',
            marker=dict(
                size=3,
                color=data['impliedVolatility'],
                colorscale='Viridis',
                opacity=0.8
            ),
            text=data['strike'],
            hovertemplate='Moneyness: %{x:.2f}<br>Time: %{y:.2f} Yr<br>IV: %{z:.2%}<br>Strike: %{text}<extra></extra>'
        )])

        # Optional: Add a mesh for better visualization of the "Surface" shape
        # We can use Mesh3d, but without regular grid it might look jagged. 
        fig.add_trace(go.Mesh3d(
            x=data['moneyness'],
            y=data['T'],
            z=data['impliedVolatility'],
            color='lightblue',
            opacity=0.3,
            intensity=data['impliedVolatility'],
            colorscale='Viridis'
        ))

        fig.update_layout(
            title=title,
            scene=dict(
                xaxis_title='Moneyness (K/S)',
                yaxis_title='Time to Maturity (Years)',
                zaxis_title='Implied Volatility',
            ),
            width=900,
            height=700,
            margin=dict(l=0, r=0, b=0, t=40)
        )
        
        # Save as static image if path provided
        if save_path:
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            fig.write_image(save_path, scale=2)
            print(f"Volatility surface image saved to '{save_path}'.")

        fig.show()

if __name__ == "__main__":
    plotter = VolSurfacePlotter("SPY")
    data = plotter.fetch_surface_data()
    plotter.plot_surface(data)
