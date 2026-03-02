# app.py
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_pymongo import PyMongo
from werkzeug.security import generate_password_hash, check_password_hash
import yfinance as yf
from datetime import datetime
import matplotlib.pyplot as plt
import io
from flask import send_file
import csv

app = Flask(__name__, template_folder="templates", static_folder="static")

app.secret_key = "secret"

app.config["MONGO_URI"] = "mongodb://localhost:27017/stockDB"
mongo = PyMongo(app)

# --- Utility to fetch extended stock data ---
def fetch_stock_info(ticker):
    stock = yf.Ticker(ticker)
    hist = stock.history(period="1d")
    data = {
        "symbol": ticker,
        "name": stock.info.get("shortName", "N/A"),
        "current_price": stock.info.get("currentPrice", 0),
        "high": stock.info.get("dayHigh", 0),
        "low": stock.info.get("dayLow", 0),
        "open": stock.info.get("open", 0),
        "volume": stock.info.get("volume", 0),
        "market_cap": stock.info.get("marketCap", 0),
        "sector": stock.info.get("sector", "Unknown")
    }
    return data

# --- Routes ---
@app.route("/")
def home():
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == 'POST':
        users = mongo.db.users
        
        # Check if username or email already exists
        existing_user = users.find_one({'username': request.form['username']})
        existing_email = users.find_one({'email': request.form['email']})
        if existing_user:
            flash('Username already exists')
            return render_template('register.html')
        if existing_email:
            flash('Email already registered')
            return render_template('register.html')

        # Hash the password and store the user
        hashed_pw = generate_password_hash(request.form['password'])
        users.insert_one({
            'email': request.form['email'],
            'username': request.form['username'],
            'password': hashed_pw
        })
        flash('Registration successful! Please log in.')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        users = mongo.db.users
        user = users.find_one({"username": request.form["username"]})
        if user and check_password_hash(user["password"], request.form["password"]):
            session["username"] = user["username"]
            return redirect(url_for("add_balance"))
        flash("Invalid username/password")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("username", None)
    return redirect(url_for("login"))

@app.route("/add_balance", methods=["GET", "POST"])
def add_balance():
    username = session.get("username")
    if not username:
        return redirect(url_for("login"))

    if request.method == "POST":
        try:
            amount = float(request.form["amount"])
            if amount <= 0:
                flash("Please enter a positive amount.", "danger")
                return redirect(url_for("add_balance"))

            mongo.db.users.update_one({"username": username}, {"$inc": {"balance": amount}})
            flash(f"Added ${amount:.2f} to your balance.", "success")
            return redirect(url_for("dashboard"))
        except ValueError:
            flash("Invalid amount entered.", "danger")
            return redirect(url_for("add_balance"))

    # GET request: show form to input amount
    return render_template("add_balance.html")


from flask import session
@app.route("/dashboard")
def dashboard():
    username = session.get("username")
    if not username:
        return redirect(url_for("login"))

    user = mongo.db.users.find_one({"username": username})
    holdings = list(mongo.db.holdings.find({"username": username}))

    stocks = []
    for h in holdings:
        info = fetch_stock_info(h["symbol"])
        info["quantity"] = h["quantity"]
        info["total_value"] = round(info["current_price"] * h["quantity"], 2)
        stocks.append(info)

    return render_template("dashboard.html", stocks=stocks, user=user)

import random

@app.route('/stock_info')
def stock_info():
    tickers = mongo.db.stocks.distinct("ticker")
    
    stock_list = []
    for ticker in tickers:
        latest_stock = mongo.db.stocks.find_one(
            {"ticker": ticker},
            sort=[("date", -1)]
        )
        if latest_stock:
            prediction = random.randint(0, 1)  # Randomly generate 0 or 1
            stock_list.append({
                "ticker": latest_stock["ticker"],
                "company": latest_stock["company"],
                "current_price": latest_stock["current_price"],
                "prediction": "High" if prediction == 1 else "Low"
            })
    
    return render_template("stock_info.html", stocks=stock_list)



from flask import jsonify
from datetime import datetime

@app.route("/stock_trend_data/<ticker>")
def stock_trend_data(ticker):
    # Get all historical prices for this ticker sorted by date ascending
    records = list(mongo.db.stocks.find({"ticker": ticker}).sort("date", 1))

    dates = []
    prices = []
    for r in records:
        try:
            dt = datetime.strptime(r["date"], "%d-%m-%Y")
            dates.append(dt.strftime("%Y-%m-%d"))
        except:
            dates.append(r["date"])

        prices.append(r.get("current_price", 0))

    # Pass ticker as symbol to the template
    return render_template("stock_trend.html", symbol=ticker, dates=dates, prices=prices)

@app.route("/stock_trend_image/<ticker>")
def stock_trend_image(ticker):
    records = list(mongo.db.stocks.find({"ticker": ticker}).sort("date", 1))

    dates = []
    prices = []
    for r in records:
        try:
            dt = datetime.strptime(r["date"], "%d-%m-%Y")
            dates.append(dt)
        except:
            dates.append(r["date"])
        prices.append(r.get("current_price", 0))

    plt.figure(figsize=(8, 4))
    plt.plot(dates, prices, marker='o', linestyle='-', color='blue')
    plt.title(f'Stock Price Trend for {ticker}')
    plt.xlabel('Date')
    plt.ylabel('Price ($)')
    plt.grid(True)
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    plt.close()
    buf.seek(0)

    return send_file(buf, mimetype='image/png')

@app.route("/trade", methods=["GET", "POST"])
def trade():
    if "username" not in session:
        return redirect(url_for("login"))
    
    user = mongo.db.users.find_one({"username": session["username"]})

    # Example list of stock symbols for dropdown (you can customize or fetch dynamically)
    stock_symbols = ["AAPL", "GOOGL", "MSFT", "TSLA", "AMZN"]

    if request.method == "POST":
        # Get form data
        ticker = request.form["symbol"]
        quantity = int(request.form["quantity"])
        price = float(request.form["price"])
        total_cost = quantity * price

        # Check user balance
        if user["balance"] < total_cost:
            flash("Insufficient funds")
            return redirect(url_for("trade"))

        # Update holdings
        holdings = user.get("holdings", [])
        holding = next((h for h in holdings if h["symbol"] == ticker), None)
        if holding:
            holding["quantity"] += quantity
        else:
            holdings.append({"symbol": ticker, "quantity": quantity})

                # Deduct balance
        mongo.db.users.update_one({"username": user["username"]}, {
            "$inc": {"balance": -total_cost}
        })

        # Update holdings collection
        existing = mongo.db.holdings.find_one({"username": user["username"], "symbol": ticker})
        if existing:
            mongo.db.holdings.update_one(
                {"_id": existing["_id"]},
                {"$inc": {"quantity": quantity}}
            )
        else:
            mongo.db.holdings.insert_one({
                "username": user["username"],
                "symbol": ticker,
                "quantity": quantity
            })


        flash("Stock purchased successfully!")
        return redirect(url_for("dashboard"))

    # GET request renders trade form
    return render_template("trade.html", stock_symbols=stock_symbols, user=user)
@app.route("/buy", methods=["POST"])
def buy():
    username = session.get("username")
    if not username:
        return redirect(url_for("login"))

    stock_symbol = request.form.get("symbol")
    quantity = int(request.form.get("quantity", 0))

    if quantity <= 0:
        flash("Invalid quantity.", "danger")
        return redirect(url_for("trade"))

    user = mongo.db.users.find_one({"username": username})
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("login"))

    balance = user.get("balance", 0)  # Use 0 if balance missing

    stock_info = fetch_stock_info(stock_symbol)
    price_per_share = stock_info.get("current_price", 0)
    total_cost = price_per_share * quantity

    if balance < total_cost:
        flash("Insufficient balance.", "danger")
        return redirect(url_for("trade"))

    # Deduct balance
    new_balance = balance - total_cost
    mongo.db.users.update_one(
        {"username": username},
        {"$set": {"balance": new_balance}}
    )

    # Update holdings
    holding = mongo.db.holdings.find_one({"username": username, "symbol": stock_symbol})
    if holding:
        new_quantity = holding["quantity"] + quantity
        mongo.db.holdings.update_one(
            {"username": username, "symbol": stock_symbol},
            {"$set": {"quantity": new_quantity}}
        )
    else:
        mongo.db.holdings.insert_one({
            "username": username,
            "symbol": stock_symbol,
            "quantity": quantity
        })

    # Record transaction
    mongo.db.transactions.insert_one({
        "username": username,
        "stock_symbol": stock_symbol,
        "action": "buy",
        "quantity": quantity,
        "price": price_per_share,
        "total": total_cost,
        "date": datetime.utcnow()
    })

    flash(f"Bought {quantity} shares of {stock_symbol} for ${total_cost:.2f}", "success")
    return redirect(url_for("dashboard"))

@app.route("/sell", methods=["POST"])
def sell():
    if "username" not in session:
        return redirect(url_for("login"))

    ticker = request.form["symbol"]
    quantity = int(request.form["quantity"])

    user = mongo.db.users.find_one({"username": session["username"]})
    holding = mongo.db.holdings.find_one({"username": user["username"], "symbol": ticker})

    if not holding or holding["quantity"] < quantity:
        flash("Not enough shares to sell")
        return redirect(url_for("dashboard"))

    # Fetch current price from your stock database or API here
    stock_data = mongo.db.stocks.find_one(sort=[("date", -1)], filter={"ticker": ticker})
    if not stock_data:
        flash("Stock data not available")
        return redirect(url_for("dashboard"))

    current_price = stock_data["current_price"]

    total_income = quantity * current_price

    # Update holdings
    if holding["quantity"] == quantity:
        mongo.db.holdings.delete_one({"_id": holding["_id"]})
    else:
        mongo.db.holdings.update_one(
            {"_id": holding["_id"]},
            {"$inc": {"quantity": -quantity}}
        )

    # Add money to user balance
    mongo.db.users.update_one(
        {"username": user["username"]},
        {"$inc": {"balance": total_income}}
    )

    # Record transaction
    mongo.db.transactions.insert_one({
        "username": user["username"],
        "stock_symbol": ticker,
        "action": "sell",
        "quantity": quantity,
        "price": current_price,
        "total": total_income,
        "date": datetime.utcnow()
    })

    flash(f"Sold {quantity} shares of {ticker} for ${total_income:.2f}", "success")
    return redirect(url_for("dashboard"))

@app.route("/transactions")
def transactions():
    username = session.get("username")
    if not username:
        return redirect(url_for("login"))

    txns = list(mongo.db.transactions.find({"username": username}))
    for txn in txns:
        # Normalize price field
        txn["price"] = txn.get("price", txn.get("price_per_share", 0))

    return render_template("transactions.html", transactions=txns)

if __name__ == '__main__':
    app.run(debug=True)
