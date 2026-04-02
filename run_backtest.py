import sys
import os
import pandas as pd

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'src')))

from trading.backtester import BacktestEngine

def run_comparison():
    ticker = "SPY"
    years = [2022, 2023]
    use_filters = [False, True]
    results = []

    print(f"Running Delta-Neutral Backtest Comparison for {ticker} (2022 vs 2023 | Filtered vs Unfiltered)...\n")

    for year in years:
        start_date = f"{year}-01-01"
        end_date = f"{year}-12-31"
        
        for use_filter in use_filters:
            Label = f"{year} {'(Filtered)' if use_filter else '(Unfiltered)'}"
            print(f"--- Simulating {Label} ---")
            
            engine = BacktestEngine(ticker, start_date, end_date, use_trend_filter=use_filter)
            metrics = engine.run()
            
            if metrics:
                metrics['Scenario'] = Label
                metrics['Filter'] = 'ON' if use_filter else 'OFF'
                metrics['Year'] = year
                results.append(metrics)
            else:
                print(f"Failed to get metrics for {Label}")

    if not results:
        print("No results to compare.")
        return

    # Create Comparison DataFrame
    df = pd.DataFrame(results)
    
    # Select and Rename Columns for display
    # key mapping: theta_pnl, transaction_costs, directional_pnl
    display_cols = ['Scenario', 'total_pnl', 'return_pct', 'theta_pnl', 'transaction_costs', 'directional_pnl']
    comparison = df[display_cols].copy()
    comparison.columns = ['Scenario', 'Total P&L ($)', 'Return (%)', 'Theta ($)', 'Costs ($)', 'Whipsaw/Vega ($)']
    
    # Formatting
    pd.options.display.float_format = '{:,.2f}'.format
    
    print("\n" + "="*100)
    print("PERFORMANCE COMPARISON: P&L ATTRIBUTION")
    print("="*100)
    print(comparison.to_string(index=False))
    print("="*100)

if __name__ == "__main__":
    run_comparison()
