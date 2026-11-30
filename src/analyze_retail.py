"""Execute SQL analytics + RFM Customer Segmentation + Mall K-Means Clustering
Outputs charts to reports/ and summary JSON metrics to docs/summary.json.
"""

import json
import os
import sqlite3
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, "data")
    reports_dir = os.path.join(base_dir, "reports")
    docs_dir = os.path.join(base_dir, "docs")
    os.makedirs(reports_dir, exist_ok=True)
    os.makedirs(docs_dir, exist_ok=True)

    db_path = os.path.join(data_dir, "retail.db")
    with sqlite3.connect(db_path) as conn:
        monthly_df = pd.read_sql_query(
            """
            WITH monthly AS (
                SELECT
                    strftime('%Y-%m', order_date) AS month,
                    COUNT(*) AS order_count,
                    ROUND(SUM(total_amount), 2) AS revenue,
                    ROUND(SUM(profit_amount), 2) AS profit,
                    ROUND(AVG(total_amount), 2) AS avg_order_value
                FROM orders
                GROUP BY strftime('%Y-%m', order_date)
            )
            SELECT
                month, order_count, revenue, profit, avg_order_value,
                ROUND((revenue - LAG(revenue) OVER (ORDER BY month)) * 100.0 /
                      NULLIF(LAG(revenue) OVER (ORDER BY month), 0), 2) AS mom_growth_pct
            FROM monthly
            ORDER BY month;
            """,
            conn,
        )
        region_df = pd.read_sql_query(
            """
            SELECT c.region,
                   COUNT(DISTINCT c.customer_id) AS customers,
                   COUNT(o.order_id) AS total_orders,
                   ROUND(SUM(o.total_amount), 2) AS revenue,
                   ROUND(SUM(o.profit_amount), 2) AS profit
            FROM customers c
            JOIN orders o ON c.customer_id = o.customer_id
            GROUP BY c.region
            ORDER BY revenue DESC;
            """,
            conn,
        )
        cat_df = pd.read_sql_query(
            """
            SELECT category,
                   SUM(quantity) AS units_sold,
                   ROUND(SUM(line_revenue), 2) AS revenue
            FROM order_items
            GROUP BY category
            ORDER BY revenue DESC;
            """,
            conn,
        )
        orders_df = pd.read_sql_query("SELECT * FROM orders", conn)

    # RFM Customer Segmentation
    orders_df["order_date"] = pd.to_datetime(orders_df["order_date"])
    ref_date = orders_df["order_date"].max() + pd.Timedelta(days=1)
    rfm = (
        orders_df.groupby("customer_id")
        .agg(
            recency=("order_date", lambda s: (ref_date - s.max()).days),
            frequency=("order_id", "count"),
            monetary=("total_amount", "sum"),
        )
        .reset_index()
    )

    rfm["r_score"] = pd.qcut(rfm["recency"], 4, labels=[4, 3, 2, 1]).astype(int)
    rfm["f_score"] = pd.qcut(rfm["frequency"].rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
    rfm["m_score"] = pd.qcut(rfm["monetary"], 4, labels=[1, 2, 3, 4]).astype(int)
    rfm["rfm_sum"] = rfm["r_score"] + rfm["f_score"] + rfm["m_score"]

    def label_segment(score):
        if score >= 10:
            return "Champions"
        if score >= 8:
            return "Loyal Customers"
        if score >= 5:
            return "Potential Loyalists"
        return "At-Risk"

    rfm["segment"] = rfm["rfm_sum"].apply(label_segment)
    seg_summary = (
        rfm.groupby("segment")
        .agg(
            customers=("customer_id", "count"),
            avg_monetary=("monetary", "mean"),
            total_revenue=("monetary", "sum"),
        )
        .round(2)
        .reset_index()
        .sort_values("total_revenue", ascending=False)
    )

    # Pareto 80/20 concentration
    rfm_sorted = rfm.sort_values("monetary", ascending=False).reset_index(drop=True)
    top20_n = int(np.ceil(len(rfm_sorted) * 0.20))
    top20_share = round(rfm_sorted.iloc[:top20_n]["monetary"].sum() * 100.0 / rfm_sorted["monetary"].sum(), 2)

    # Real Mall_Customers.csv K-Means Clustering (k=5)
    mall_df = pd.read_csv(os.path.join(data_dir, "Mall_Customers.csv"))
    features = mall_df[["Annual Income (k$)", "Spending Score (1-100)"]]
    scaled = StandardScaler().fit_transform(features)
    km = KMeans(n_clusters=5, random_state=42, n_init=10)
    mall_df["Cluster"] = km.fit_predict(scaled)

    # Save visual reports
    sns.set_theme(style="darkgrid")
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(monthly_df["month"], monthly_df["revenue"] / 1000, marker="o", color="#ec4899", linewidth=2.5, label="Revenue (INR k)")
    ax.plot(monthly_df["month"], monthly_df["profit"] / 1000, marker="s", color="#8b5cf6", linewidth=2, label="Profit (INR k)")
    ax.set_title("Monthly Revenue & Profit Trajectory (SQLite + Pandas)")
    ax.set_ylabel("INR (Thousands)")
    ax.tick_params(axis="x", rotation=45)
    ax.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(reports_dir, "monthly_revenue_trend.png"), dpi=150)
    plt.close()

    fig, ax = plt.subplots(figsize=(7.5, 5))
    sns.scatterplot(
        data=mall_df,
        x="Annual Income (k$)",
        y="Spending Score (1-100)",
        hue="Cluster",
        palette="Set2",
        s=75,
        ax=ax,
    )
    ax.set_title("Mall Customers Behavioral Segmentation (K-Means, K=5)")
    plt.tight_layout()
    plt.savefig(os.path.join(reports_dir, "mall_kmeans_clusters.png"), dpi=150)
    plt.close()

    summary = {
        "kpis": {
            "total_customers": int(len(rfm)),
            "total_orders": int(len(orders_df)),
            "total_revenue": round(float(orders_df["total_amount"].sum()), 2),
            "total_profit": round(float(orders_df["profit_amount"].sum()), 2),
            "avg_order_value": round(float(orders_df["total_amount"].mean()), 2),
            "pareto_top20_revenue_share_pct": top20_share,
            "repeat_buyer_pct": round(float((rfm["frequency"] > 1).mean() * 100), 2),
        },
        "monthly": monthly_df.replace({np.nan: None}).to_dict(orient="records"),
        "regions": region_df.replace({np.nan: None}).to_dict(orient="records"),
        "categories": cat_df.replace({np.nan: None}).to_dict(orient="records"),
        "rfm_segments": seg_summary.replace({np.nan: None}).to_dict(orient="records"),
        "mall_clusters": [
            {
                "cluster": int(c),
                "count": int(len(g)),
                "avg_income": round(float(g["Annual Income (k$)"].mean()), 1),
                "avg_score": round(float(g["Spending Score (1-100)"].mean()), 1),
            }
            for c, g in mall_df.groupby("Cluster")
        ],
    }

    with open(os.path.join(docs_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("Retail KPIs:", json.dumps(summary["kpis"], indent=2))
    print("RFM Segments:\n", seg_summary.to_string(index=False))


if __name__ == "__main__":
    main()
