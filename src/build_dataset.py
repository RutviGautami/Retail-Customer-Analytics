"""Generate a normalized 3-table SQLite retail database (customers, orders, order_items)
plus raw CSV exports for reproducible SQL and Python analytics.
"""

import os
import sqlite3
from datetime import datetime, timedelta
import numpy as np
import pandas as pd


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, "data")
    os.makedirs(data_dir, exist_ok=True)

    rng = np.random.default_rng(2026)

    regions = ["West India", "South India", "North India", "East India"]
    segments = ["Consumer", "Small Business", "Enterprise"]
    categories = {
        "Electronics": [("Wireless Mouse", 1299), ("Noise-Canceling Headset", 4499), ("USB-C Hub", 2199), ("Mechanical Keyboard", 3899)],
        "Home & Living": [("Ceramic Desk Lamp", 1699), ("Ergonomic Cushion", 1499), ("Minimalist Organizer", 899)],
        "Apparel": [("Cotton Jacket", 2799), ("Running Sneakers", 3499), ("Linen Tote", 799)],
        "Stationery & Books": [("Analytics Handbook", 999), ("Hardcover Dot Journal", 549), ("Dual-Tip Pen Set", 699)],
    }
    payments = ["UPI", "Credit Card", "Debit Card", "Net Banking"]

    n_customers = 650
    start_date = datetime(2025, 1, 1)
    signup_offsets = rng.integers(0, 330, size=n_customers)

    customers = pd.DataFrame({
        "customer_id": np.arange(1, n_customers + 1),
        "region": rng.choice(regions, size=n_customers, p=[0.34, 0.28, 0.24, 0.14]),
        "account_tier": rng.choice(segments, size=n_customers, p=[0.62, 0.25, 0.13]),
        "signup_date": [(start_date + timedelta(days=int(d))).strftime("%Y-%m-%d") for d in signup_offsets],
    })

    orders_rows = []
    items_rows = []
    order_id = 1
    item_id = 1

    # Generate repeat buying behavior skewed toward early cohorts and active customers
    for cust in customers.itertuples():
        c_signup = datetime.strptime(cust.signup_date, "%Y-%m-%d")
        max_days = max(1, (datetime(2025, 12, 31) - c_signup).days)
        n_orders = int(rng.choice([1, 2, 3, 4, 5, 7, 10], p=[0.22, 0.24, 0.20, 0.14, 0.10, 0.06, 0.04]))

        for _ in range(n_orders):
            od = c_signup + timedelta(days=int(rng.integers(0, max_days + 1)))
            month_boost = 1.15 if od.month in (10, 11) else 1.0
            cat = rng.choice(list(categories.keys()), p=[0.38, 0.24, 0.24, 0.14])
            prod_name, base_price = categories[cat][int(rng.integers(0, len(categories[cat])))]
            qty = int(rng.choice([1, 2, 3], p=[0.68, 0.24, 0.08]))
            discount = float(rng.choice([0.0, 0.05, 0.10, 0.15, 0.20], p=[0.42, 0.22, 0.18, 0.12, 0.06]))
            unit_price = round(base_price * month_boost, 2)
            revenue = round(unit_price * qty * (1 - discount), 2)
            margin_rate = {"Electronics": 0.22, "Home & Living": 0.34, "Apparel": 0.41, "Stationery & Books": 0.48}[cat]
            profit = round(revenue * margin_rate - (discount * revenue * 0.25), 2)

            orders_rows.append({
                "order_id": order_id,
                "customer_id": cust.customer_id,
                "order_date": od.strftime("%Y-%m-%d"),
                "payment_method": str(rng.choice(payments, p=[0.46, 0.27, 0.17, 0.10])),
                "total_amount": revenue,
                "profit_amount": profit,
                "discount_pct": int(discount * 100),
            })
            items_rows.append({
                "item_id": item_id,
                "order_id": order_id,
                "category": cat,
                "product_name": prod_name,
                "quantity": qty,
                "unit_price": unit_price,
                "line_revenue": revenue,
            })
            order_id += 1
            item_id += 1

    orders = pd.DataFrame(orders_rows)
    order_items = pd.DataFrame(items_rows)

    customers.to_csv(os.path.join(data_dir, "customers.csv"), index=False)
    orders.to_csv(os.path.join(data_dir, "orders.csv"), index=False)
    order_items.to_csv(os.path.join(data_dir, "order_items.csv"), index=False)

    db_path = os.path.join(data_dir, "retail.db")
    if os.path.exists(db_path):
        os.remove(db_path)

    with sqlite3.connect(db_path) as conn:
        customers.to_sql("customers", conn, index=False)
        orders.to_sql("orders", conn, index=False)
        order_items.to_sql("order_items", conn, index=False)

    print(f"Built retail.db: {len(customers)} customers, {len(orders)} orders, total revenue={orders['total_amount'].sum():.2f}")


if __name__ == "__main__":
    main()
