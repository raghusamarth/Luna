import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib

df = pd.read_csv(r"C:\Users\raghu\Downloads\shit\DBMS_STOCK\stocks_combined.csv")
df.columns = df.columns.str.lower()

# Create target (next day price up/down)
df['target'] = (df['close'].shift(-1) > df['close']).astype(int)

# Drop last row only (since its target is NaN)
df = df[:-1]

print("Data shape:", df.shape)
print("Columns:", df.columns.tolist())

X = df.drop(columns=['target', 'date', 'ticker', 'company', 'sector'])
y = df['target']

print("Features shape:", X.shape)
print("Any NaNs in features:\n", X.isna().sum())

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

rf = RandomForestClassifier(n_estimators=100, random_state=42)
rf.fit(X_train, y_train)

y_pred = rf.predict(X_test)
print(classification_report(y_test, y_pred))

df['prediction'] = rf.predict(X)

df[['date', 'prediction']].to_csv("rf_predictions.csv", index=False)
joblib.dump(rf, "rf_model.joblib")
