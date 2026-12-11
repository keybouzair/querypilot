"""Create a reproducible, synthetic Indian digital-payments dataset."""
from __future__ import annotations

import os
import random
from datetime import date, timedelta

from sqlalchemy import create_engine, text

SEED = 20250115
REGIONS = [("Delhi", "New Delhi", "North"), ("Haryana", "Gurugram", "North"), ("Karnataka", "Bengaluru", "South"), ("Tamil Nadu", "Chennai", "South"), ("Maharashtra", "Mumbai", "West"), ("Gujarat", "Ahmedabad", "West"), ("West Bengal", "Kolkata", "East"), ("Odisha", "Bhubaneswar", "East"), ("Madhya Pradesh", "Indore", "Central"), ("Telangana", "Hyderabad", "South")]
CATEGORIES = ["Grocery", "Food Delivery", "E-commerce", "Travel", "Utilities", "Pharmacy", "Entertainment"]
METHODS = ["UPI", "Card", "NetBanking", "Wallet"]


def schema(engine) -> None:
    ddl = [
        "DROP TABLE IF EXISTS refunds", "DROP TABLE IF EXISTS transactions", "DROP TABLE IF EXISTS merchants", "DROP TABLE IF EXISTS customers", "DROP TABLE IF EXISTS regions",
        "CREATE TABLE regions (region_id INTEGER PRIMARY KEY, state TEXT NOT NULL, city TEXT NOT NULL, zone TEXT NOT NULL)",
        "CREATE TABLE customers (customer_id INTEGER PRIMARY KEY, age_group TEXT NOT NULL, segment TEXT NOT NULL, region_id INTEGER NOT NULL REFERENCES regions(region_id), signup_date DATE NOT NULL)",
        "CREATE TABLE merchants (merchant_id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, region_id INTEGER NOT NULL REFERENCES regions(region_id), onboarded_date DATE NOT NULL)",
        "CREATE TABLE transactions (txn_id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(customer_id), merchant_id INTEGER NOT NULL REFERENCES merchants(merchant_id), txn_date DATE NOT NULL, amount_inr NUMERIC NOT NULL, payment_method TEXT NOT NULL, status TEXT NOT NULL, failure_reason TEXT)",
        "CREATE TABLE refunds (refund_id INTEGER PRIMARY KEY, txn_id INTEGER NOT NULL REFERENCES transactions(txn_id), refund_date DATE NOT NULL, amount_inr NUMERIC NOT NULL)",
        "CREATE INDEX idx_transactions_date ON transactions(txn_date)", "CREATE INDEX idx_transactions_merchant ON transactions(merchant_id)", "CREATE INDEX idx_transactions_status ON transactions(status)",
    ]
    with engine.begin() as c:
        for statement in ddl:
            c.execute(text(statement))


def seed() -> None:
    random.seed(SEED)
    url = os.getenv("ADMIN_DATABASE_URL", "sqlite:///querypilot.db")
    engine = create_engine(url)
    schema(engine)
    start, end = date(2024, 1, 1), date(2025, 12, 31)
    days = (end - start).days + 1
    customer_count, merchant_count = 5000, 300
    transaction_count = int(os.getenv("DATASET_TRANSACTIONS", "200000"))
    with engine.begin() as c:
        c.execute(text("INSERT INTO regions(region_id,state,city,zone) VALUES (:id,:state,:city,:zone)"), [{"id": i + 1, "state": r[0], "city": r[1], "zone": r[2]} for i, r in enumerate(REGIONS)])
        c.execute(text("INSERT INTO customers VALUES (:id,:age,:segment,:region,:signup)"), [{"id": i, "age": random.choice(["18-24", "25-34", "35-44", "45-54", "55+"]), "segment": random.choices(["New", "Regular", "Premium"], [25, 60, 15])[0], "region": random.randint(1, 10), "signup": start + timedelta(days=random.randrange(days))} for i in range(1, customer_count + 1)])
        c.execute(text("INSERT INTO merchants VALUES (:id,:name,:category,:region,:onboarded)"), [{"id": i, "name": f"{random.choice(CATEGORIES)} Hub {i:03d}", "category": random.choice(CATEGORIES), "region": random.randint(1, 10), "onboarded": start + timedelta(days=random.randrange(500))} for i in range(1, merchant_count + 1)])
        transactions, refunds = [], []
        for txn_id in range(1, transaction_count + 1):
            d = start + timedelta(days=random.randrange(days))
            merchant = random.randint(1, merchant_count)
            method = random.choices(METHODS, [68, 18, 8, 6])[0]
            # Diwali/last days surge; recent West-region revenue dip and July UPI outage pattern.
            seasonal = 1.5 if (d.month == 11 and d.day < 12) or d.day >= 27 else 1.0
            west_dip = 0.55 if (d.year == 2025 and d.month in (10, 11, 12) and merchant % 10 in (5, 6)) else 1.0
            failure_p = 0.04 + (0.12 if method == "UPI" and d.weekday() in (0, 1) and d.month == 7 else 0)
            status = "FAILED" if random.random() < failure_p else ("PENDING" if random.random() < 0.01 else "SUCCESS")
            amount = round(random.lognormvariate(6.2, 0.75) * seasonal * west_dip, 2)
            reason = random.choice(["Bank timeout", "Insufficient balance", "Network error"]) if status == "FAILED" else None
            transactions.append({"id": txn_id, "customer": random.randint(1, customer_count), "merchant": merchant, "date": d, "amount": amount, "method": method, "status": status, "reason": reason})
            if status == "SUCCESS" and random.random() < 0.025:
                refunds.append({"id": len(refunds) + 1, "txn": txn_id, "date": d + timedelta(days=random.randint(1, 14)), "amount": round(amount * random.uniform(.3, 1), 2)})
            if len(transactions) == 5000:
                c.execute(text("INSERT INTO transactions VALUES (:id,:customer,:merchant,:date,:amount,:method,:status,:reason)"), transactions); transactions = []
        if transactions: c.execute(text("INSERT INTO transactions VALUES (:id,:customer,:merchant,:date,:amount,:method,:status,:reason)"), transactions)
        if refunds: c.execute(text("INSERT INTO refunds VALUES (:id,:txn,:date,:amount)"), refunds)
        if engine.dialect.name == "postgresql":
            c.execute(text("DO $$ BEGIN CREATE ROLE querypilot_ro LOGIN PASSWORD 'querypilot_ro'; EXCEPTION WHEN duplicate_object THEN NULL; END $$;"))
            c.execute(text("GRANT CONNECT ON DATABASE querypilot TO querypilot_ro; GRANT USAGE ON SCHEMA public TO querypilot_ro; GRANT SELECT ON ALL TABLES IN SCHEMA public TO querypilot_ro"))
    print(f"Seeded {transaction_count:,} transactions and {len(refunds):,} refunds into {url}")


if __name__ == "__main__":
    seed()
