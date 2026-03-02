import pandas as pd
from pymongo import MongoClient
import joblib

# --- CONFIG ---
csv_path = r"C:\Users\raghu\Downloads\shit\DBMS_STOCK\stocks_combined.csv"  # Your CSV file path

mongo_uri = "mongodb://localhost:27017"
db_name = "stock_analysis_db"
collection_name = "stocks_with_predictions"

model_path = r"C:\Users\raghu\Downloads\shit\DBMS_STOCK\mlmod\lunaa.joblib"
scaler_path = r"C:\Users\raghu\Downloads\shit\DBMS_STOCK\mlmod\scaler.joblib"

# --- LOAD CSV ---
data = pd.read_csv(csv_path)

# --- FEATURE ENGINEERING ---
data["MA_5"] = data["Close"].rolling(window=5).mean()
data["MA_10"] = data["Close"].rolling(window=10).mean()

# Drop rows with NaN from rolling calculations
data = data.dropna().reset_index(drop=True)

# Select features for prediction
features = data[["Close", "Volume", "MA_5", "MA_10"]]

# --- LOAD SCALER AND MODEL ---
scaler = joblib.load(scaler_path)
model = joblib.load(model_path)

# --- SCALE FEATURES ---
features_scaled = scaler.transform(features)

# --- PREDICT ---
data["prediction"] = model.predict(features_scaled)

# --- CONNECT TO MONGO ---
client = MongoClient(mongo_uri)
db = client[db_name]
collection = db[collection_name]

# --- INSERT DATA INTO MONGO ---
records = data.to_dict(orient="records")
result = collection.insert_many(records)

print(f"Inserted {len(result.inserted_ids)} records into MongoDB collection '{collection_name}'")
