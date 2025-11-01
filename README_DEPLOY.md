# Supplier Performance Tracker (Streamlit)

A quick dashboard for supplier KPIs: on-time %, lead time, fill rate, defect rate, spend, and a composite score.

## Files
- `supplier_tracker_app.py` — the Streamlit app entry point
- `supplier_performance_demo.csv` — demo data (optional; used when no file is uploaded)

## Local Run
```bash
pip install -r requirements.txt
streamlit run supplier_tracker_app.py
```

## Deploy to Streamlit Community Cloud (Public)
1. Create a GitHub repo and upload:
   - `supplier_tracker_app.py`
   - `supplier_performance_demo.csv`
   - `requirements.txt`
2. Go to https://streamlit.io/cloud and click **New app**.
3. Select your GitHub repo, branch (e.g., `main`), and set **Main file path** to `supplier_tracker_app.py`.
4. Click **Deploy**.

> Note: Public deploys require a **public GitHub repo**. Do not include sensitive data. Alternatively, keep the app public but require users to upload their own files.

## Private Options
- Make the repo private and use a paid plan / enterprise to deploy privately.
- Or self-host Streamlit on your own server/VPC/VPN.
