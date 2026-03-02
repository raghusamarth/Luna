import yfinance as yf
import pandas as pd

tickers = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "FB", "NVDA", "JPM", "V", "DIS"]

# Download historical data for all tickers (1 year)
hist_data = yf.download(tickers, period="15y")

# hist_data has MultiIndex columns like ('Close', 'AAPL'), ('Volume', 'AAPL'), etc.

# We'll flatten columns so they become like Close_AAPL, Volume_AAPL, etc.
hist_data.columns = ['_'.join(col).strip() for col in hist_data.columns.values]

# Prepare a list to hold company info dictionaries
company_infos = []

for ticker in tickers:
    stock = yf.Ticker(ticker)
    info = stock.info
    
    company_info = {
        "Ticker": ticker,
        "Company": info.get("longName", "N/A"),
        "Sector": info.get("sector", "N/A"),
        "Market Cap": info.get("marketCap", "N/A"),
        "Previous Close": info.get("previousClose", "N/A"),
        "Current Price": info.get("currentPrice", "N/A")
    }
    company_infos.append(company_info)

# Convert list of dicts to DataFrame
info_df = pd.DataFrame(company_infos)

# Since hist_data index is datetime, we want to merge info_df to each row.
# To do that, repeat info_df for every date row in hist_data

# Number of dates
dates_count = len(hist_data)

# Repeat company info for each date
info_expanded = pd.DataFrame(
    info_df.values.repeat(dates_count, axis=0),
    columns=info_df.columns
)

# Create a date column repeated for each ticker
dates_repeated = hist_data.index.to_list() * len(tickers)

info_expanded["Date"] = dates_repeated

# Prepare historical data in long format to merge
# hist_data is wide with columns like Close_AAPL, Volume_AAPL, etc.
# We want to melt it to Date, Ticker, Close, Volume, etc.

# First reset index so Date becomes a column
hist_data_reset = hist_data.reset_index()

# Melt for each price/volume field per ticker
records = []

for ticker in tickers:
    subset = hist_data_reset[["Date"] + [col for col in hist_data_reset.columns if col.endswith(f"_{ticker}")]]
    
    # Rename columns to remove ticker suffix
    subset = subset.rename(columns=lambda x: x.replace(f"_{ticker}", "") if x != "Date" else x)
    
    # Add ticker column
    subset["Ticker"] = ticker
    
    records.append(subset)

# Concatenate all ticker subsets vertically
long_hist_data = pd.concat(records, ignore_index=True)

# Now merge company info and historical data on Date and Ticker
final_df = pd.merge(long_hist_data, info_df, on="Ticker")

# Rearrange columns for clarity
cols = ["Date", "Ticker", "Company", "Sector", "Market Cap", "Previous Close", "Current Price"] + \
       [col for col in final_df.columns if col not in ["Date", "Ticker", "Company", "Sector", "Market Cap", "Previous Close", "Current Price"]]

final_df = final_df[cols]

# Save combined data to CSV
final_df.to_csv("big stock.csv", index=False)

print("Saved combined stock data and info to big stock.csv")
