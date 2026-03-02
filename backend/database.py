import pandas as pd
from pymongo import MongoClient

# Connect to MongoDB
client = MongoClient("mongodb://localhost:27017/")
db = client["stockDB"]
stocks_collection = db["stocks"]

# Load CSV
df = pd.read_csv("stocks_combined.csv")  # replace with your CSV filename

# Optional: Clear old entries
stocks_collection.delete_many({})

# Insert each row as a document
for _, row in df.iterrows():
    stock = {
        "date": row["Date"],
        "ticker": row["Ticker"],
        "company": row["Company"],
        "sector": row["Sector"],
        "market_cap": row["Market Cap"],
        "previous_close": row["Previous Close"],
        "current_price": row["Current Price"],
        "close": row["Close"],
        "high": row["High"],
        "low": row["Low"],
        "open": row["Open"],
        "volume": row["Volume"],
        "adj_close": row["Adj Close"],
        "prediction": row["prediction"]
    }
    stocks_collection.insert_one(stock)

print("CSV data loaded into MongoDB.")
