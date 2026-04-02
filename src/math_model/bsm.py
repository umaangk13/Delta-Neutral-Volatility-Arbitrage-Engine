import numpy as np
from scipy.stats import norm
from typing import Dict, Union

def d1(S: float, K: float, T: float, r: float, sigma: float) -> float:
    """Calculates the d1 component of the Black-Scholes formula."""
    T = np.maximum(T, 1e-5) # Prevent division by zero
    return (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))

def d2(S: float, K: float, T: float, r: float, sigma: float) -> float:
    """Calculates the d2 component of the Black-Scholes formula."""
    T = np.maximum(T, 1e-5) # Prevent division by zero
    return d1(S, K, T, r, sigma) - sigma * np.sqrt(T)

def price_option(S: float, K: float, T: float, r: float, sigma: float, option_type: str = 'call') -> float:
    """
    Calculates the theoretical price of a European option using Black-Scholes-Merton.

    Args:
        S (float): Spot price of the underlying asset.
        K (float): Strike price.
        T (float): Time to maturity in years.
        r (float): Risk-free interest rate (annualized).
        sigma (float): Volatility of the underlying asset (annualized).
        option_type (str): 'call' or 'put'.

    Returns:
        float: Theoretical option price.
    """
    d_1 = d1(S, K, T, r, sigma)
    d_2 = d2(S, K, T, r, sigma)

    if option_type == 'call':
        price = S * norm.cdf(d_1) - K * np.exp(-r * T) * norm.cdf(d_2)
    elif option_type == 'put':
        price = K * np.exp(-r * T) * norm.cdf(-d_2) - S * norm.cdf(-d_1)
    else:
        raise ValueError("Invalid option_type. Must be 'call' or 'put'.")
    
    return price

def calculate_greeks(S: float, K: float, T: float, r: float, sigma: float, option_type: str = 'call') -> Dict[str, float]:
    """
    Calculates the Greeks (Delta, Gamma, Vega, Theta, Rho) for a European option.

    Args:
        S (float): Spot price.
        K (float): Strike price.
        T (float): Time to maturity (years).
        r (float): Risk-free rate.
        sigma (float): Volatility.
        option_type (str): 'call' or 'put'.

    Returns:
        Dict[str, float]: Dictionary containing Delta, Gamma, Vega, Theta, Rho.
    """
    T = np.maximum(T, 1e-5) # Prevent division by zero
    d_1 = d1(S, K, T, r, sigma)
    d_2 = d2(S, K, T, r, sigma)
    
    # Common terms
    pdf_d1 = norm.pdf(d_1)
    cdf_d1 = norm.cdf(d_1)
    cdf_minus_d1 = norm.cdf(-d_1)
    cdf_d2 = norm.cdf(d_2)
    cdf_minus_d2 = norm.cdf(-d_2)

    # Gamma and Vega are the same for Calls and Puts
    gamma = pdf_d1 / (S * sigma * np.sqrt(T))
    vega = S * pdf_d1 * np.sqrt(T)

    if option_type == 'call':
        delta = cdf_d1
        theta = - (S * pdf_d1 * sigma) / (2 * np.sqrt(T)) - r * K * np.exp(-r * T) * cdf_d2
        rho = K * T * np.exp(-r * T) * cdf_d2
    elif option_type == 'put':
        delta = cdf_d1 - 1
        theta = - (S * pdf_d1 * sigma) / (2 * np.sqrt(T)) + r * K * np.exp(-r * T) * cdf_minus_d2
        rho = -K * T * np.exp(-r * T) * cdf_minus_d2
    else:
        raise ValueError("Invalid option_type. Must be 'call' or 'put'.")

    return {
        'delta': delta,
        'gamma': gamma,
        'vega': vega / 100, # Usually quoted for 1% change in vol
        'theta': theta / 365, # Usually quoted per day
        'rho': rho / 100 # Usually quoted for 1% change in rate
    }

def implied_volatility(market_price: float, S: float, K: float, T: float, r: float, option_type: str = 'call', tol: float = 1e-5, max_iter: int = 100) -> float:
    """
    Calculates Implied Volatility using the Newton-Raphson method.

    Args:
        market_price (float): Observed market price of the option.
        S (float): Spot price.
        K (float): Strike price.
        T (float): Time to maturity (years).
        r (float): Risk-free rate.
        option_type (str): 'call' or 'put'.
        tol (float): Tolerance for convergence.
        max_iter (int): Maximum number of iterations.

    Returns:
        float: Implied Volatility. Returns nan if convergence fails.
    """
    sigma = 0.5 # Initial guess
    for i in range(max_iter):
        price = price_option(S, K, T, r, sigma, option_type)
        vega = calculate_greeks(S, K, T, r, sigma, option_type)['vega'] * 100 # Undo scaling for calculation

        diff = market_price - price
        if abs(diff) < tol:
            return sigma
        
        if vega == 0:
            break
            
        sigma = sigma + diff / vega
        
    return np.nan
