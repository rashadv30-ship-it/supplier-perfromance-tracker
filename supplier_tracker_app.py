
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import streamlit as st

st.set_page_config(page_title="Supplier Performance Tracker", layout="wide")

st.title("Supplier Performance Tracker")

st.write("Upload your data using the provided CSV template or start with the demo file.")

uploaded = st.file_uploader("Upload CSV", type=["csv"])
if uploaded is not None:
    df = pd.read_csv(uploaded)
else:
    st.info("No file uploaded. Using demo data bundled with the app.")
    df = pd.read_csv("supplier_performance_demo.csv")

# Prep
df["order_date"] = pd.to_datetime(df["order_date"])
df["promised_date"] = pd.to_datetime(df["promised_date"])
df["arrival_date"] = pd.to_datetime(df["arrival_date"])

df["lead_time_days"] = (df["arrival_date"] - df["order_date"]).dt.days
df["promised_lead_time_days"] = (df["promised_date"] - df["order_date"]).dt.days
df["on_time"] = (df["arrival_date"] <= df["promised_date"]).astype(int)
df["short_ship_units"] = (df["quantity_ordered"] - df["quantity_received"]).clip(lower=0)
df["fill_rate"] = np.where(df["quantity_ordered"] > 0, df["quantity_received"] / df["quantity_ordered"], np.nan)
df["spend"] = df["quantity_received"] * df["unit_price"]
df["defect_rate"] = np.where(df["quantity_received"] > 0, df["defect_units"] / df["quantity_received"], np.nan)
df["month"] = df["arrival_date"].dt.to_period("M").dt.to_timestamp()

# Aggregates
supplier_summary = df.groupby("supplier_name").agg(
    orders=("po_number", "count"),
    on_time_rate=("on_time", "mean"),
    avg_lead_time=("lead_time_days", "mean"),
    avg_fill_rate=("fill_rate", "mean"),
    avg_defect_rate=("defect_rate", "mean"),
    total_spend=("spend", "sum")
).reset_index()

def minmax(series):
    if series.nunique() <= 1:
        return pd.Series(1.0, index=series.index)
    return (series - series.min()) / (series.max() - series.min())

score_df = supplier_summary.copy()
score_df["score_on_time"] = minmax(score_df["on_time_rate"])
score_df["score_fill"] = minmax(score_df["avg_fill_rate"])
score_df["score_lead"] = 1 - minmax(score_df["avg_lead_time"])
score_df["score_defect"] = 1 - minmax(score_df["avg_defect_rate"].fillna(score_df["avg_defect_rate"].max()))

w_on_time, w_lead, w_fill, w_defect = 0.45, 0.25, 0.15, 0.15
score_df["supplier_score"] = (
    w_on_time * score_df["score_on_time"] +
    w_lead * score_df["score_lead"] +
    w_fill * score_df["score_fill"] +
    w_defect * score_df["score_defect"]
)

supplier_summary = supplier_summary.merge(
    score_df[["supplier_name", "supplier_score"]],
    on="supplier_name", how="left"
).sort_values("supplier_score", ascending=False)

monthly = df.groupby(["supplier_name", "month"]).agg(
    on_time_rate=("on_time", "mean"),
    avg_lead_time=("lead_time_days", "mean"),
    defect_rate=("defect_rate", "mean"),
    spend=("spend", "sum"),
    orders=("po_number", "count")
).reset_index()

# Sidebar controls
st.sidebar.header("Filters")
sup_sel = st.sidebar.multiselect("Suppliers", options=sorted(df["supplier_name"].unique().tolist()))

filtered_df = df.copy()
if sup_sel:
    filtered_df = filtered_df[filtered_df["supplier_name"].isin(sup_sel)]

# KPI cards (top row)
col1, col2, col3, col4 = st.columns(4)
overall_on_time = filtered_df["on_time"].mean() * 100 if not filtered_df.empty else 0
overall_lead = filtered_df["lead_time_days"].mean() if not filtered_df.empty else 0
overall_defect = filtered_df["defect_rate"].mean() * 100 if not filtered_df.empty else 0
overall_spend = filtered_df["spend"].sum() if not filtered_df.empty else 0

col1.metric("On-Time %", f"{overall_on_time:.1f}%")
col2.metric("Avg Lead Time (days)", f"{overall_lead:.1f}")
col3.metric("Avg Defect %", f"{overall_defect:.2f}%")
col4.metric("Total Spend", f"${overall_spend:,.0f}")

st.subheader("Supplier Rankings")
st.dataframe(supplier_summary.rename(columns={"on_time_rate":"on_time_rate(%)"}))

# Charts
st.subheader("Charts")

# On-Time by Supplier
fig1, ax1 = plt.subplots()
ax1.bar(supplier_summary["supplier_name"], supplier_summary["on_time_rate"] * 100)
ax1.set_title("On-Time Delivery Rate by Supplier (Overall %)")
ax1.set_xlabel("Supplier")
ax1.set_ylabel("On-Time %")
plt.setp(ax1.get_xticklabels(), rotation=30, ha="right")
st.pyplot(fig1)

# Lead Time by Supplier
fig2, ax2 = plt.subplots()
ax2.bar(supplier_summary["supplier_name"], supplier_summary["avg_lead_time"])
ax2.set_title("Average Lead Time by Supplier (days)")
ax2.set_xlabel("Supplier")
ax2.set_ylabel("Lead Time (days)")
plt.setp(ax2.get_xticklabels(), rotation=30, ha="right")
st.pyplot(fig2)

# Trend (Top 3 by score)
top3 = supplier_summary.head(3)["supplier_name"].tolist()
fig3, ax3 = plt.subplots()
for s in top3:
    subset = monthly[monthly["supplier_name"] == s]
    ax3.plot(subset["month"], subset["on_time_rate"] * 100, marker="o", label=s)
ax3.set_title("Monthly On-Time Rate Trend (Top 3 Suppliers)")
ax3.set_xlabel("Month")
ax3.set_ylabel("On-Time %")
ax3.legend()
plt.setp(ax3.get_xticklabels(), rotation=30, ha="right")
st.pyplot(fig3)

# Scatter: On-Time vs Spend
fig4, ax4 = plt.subplots()
ax4.scatter(supplier_summary["on_time_rate"] * 100, supplier_summary["total_spend"] / 1000)
for _, row in supplier_summary.iterrows():
    ax4.annotate(row["supplier_name"], (row["on_time_rate"] * 100, row["total_spend"] / 1000), fontsize=8, xytext=(3,3), textcoords="offset points")
ax4.set_title("Risk/Opportunity: On-Time % vs Total Spend (k$)")
ax4.set_xlabel("On-Time %")
ax4.set_ylabel("Total Spend (thousands)")
st.pyplot(fig4)

st.caption("Weights for composite score: on-time 45%, lead time 25% (lower is better), fill rate 15%, defect rate 15% (lower is better). Change in code as needed.")
