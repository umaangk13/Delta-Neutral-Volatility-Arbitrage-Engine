from ingestion import MarketData

def main():
    # 1. Initialize the fetcher for the S&P 500 ETF (SPY)
    print("Initializing MarketData for SPY...")
    spy_data = MarketData("SPY")

    # 2. Get the current/last closing price
    print("\n--- Spot Price ---")
    current_price = spy_data.get_spot_price()
    print(f"Current SPY Price: ${current_price:.2f}")

    # 3. Get recent historical data (last 5 days)
    print("\n--- Spot History (Last 5 Days) ---")
    history_df = spy_data.get_spot_history(period="5d")
    print(history_df[['Open', 'High', 'Low', 'Close', 'Volume']]) # Filtering columns for cleaner output

    # 4. Get the nearest options chain
    print("\n--- Nearest Options Chain ---")
    calls_df, puts_df = spy_data.get_chain() # Leave date empty to get the nearest expiration
    
    print(f"\nCalls data shape (rows, columns): {calls_df.shape}")
    print("Preview of Calls (first 3 rows):")
    # Displaying just a few key columns to keep the console output readable
    columns_to_show = ['contractSymbol', 'strike', 'lastPrice', 'bid', 'ask', 'midPrice', 'impliedVolatility']
    print(calls_df[columns_to_show].head(3).to_string(index=False))

if __name__ == "__main__":
    main()