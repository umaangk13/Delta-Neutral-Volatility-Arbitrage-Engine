import sys
import os

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from math_model.bsm import price_option, calculate_greeks, implied_volatility
from data.ingestion import MarketData

def test_bsm():
    print("Testing BSM...")
    S = 100
    K = 100
    T = 1
    r = 0.05
    sigma = 0.2
    
    call_price = price_option(S, K, T, r, sigma, 'call')
    print(f"Call Price (S={S}, K={K}, T={T}, r={r}, sigma={sigma}): {call_price:.4f}")
    
    # Expected approx 10.45
    if abs(call_price - 10.4506) < 0.01:
        print("BSM Pricing: PASS")
    else:
        print("BSM Pricing: FAIL")

    greeks = calculate_greeks(S, K, T, r, sigma, 'call')
    print("Greeks:", greeks)
    
    iv = implied_volatility(10.45, S, K, T, r, 'call')
    print(f"Implied Volatility (Target 0.2): {iv:.4f}")

def test_data():
    print("\nTesting Data Ingestion...")
    ticker = "SPY"
    md = MarketData(ticker)
    
    try:
        spot = md.get_spot_price()
        print(f"Current {ticker} Spot Price: {spot}")
    except Exception as e:
        print(f"Failed to fetch spot price: {e}")

    try:
        dates = md.get_option_dates()
        print(f"Option Dates found: {len(dates)}")
        if dates:
            print(f"First expiration: {dates[0]}")
    except Exception as e:
        print(f"Failed to fetch option dates: {e}")

if __name__ == "__main__":
    test_bsm()
    test_data()
