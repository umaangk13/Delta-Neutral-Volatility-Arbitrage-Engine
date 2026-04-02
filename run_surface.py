import sys
import os

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'src')))

from visualization.surface import VolSurfacePlotter

if __name__ == "__main__":
    ticker = "SPY"
    print(f"Generating Volatility Surface for {ticker}...")
    plotter = VolSurfacePlotter(ticker)
    data = plotter.fetch_surface_data()
    
    # Save image for README
    save_path = os.path.join(os.path.dirname(__file__), 'images', 'volatility_surface.png')
    plotter.plot_surface(data, save_path=save_path)
