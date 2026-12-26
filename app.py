import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

st.set_page_config(page_title="Customer Churn Analysis", page_icon="📊", layout="wide")
st.title("📊 Customer Churn Analysis")
st.caption("Telecom customer churn insights, charts and retention recommendations")

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
DEFAULT_FILE = DATA_DIR / "Telco-Customer-Churn.csv"
DATA_URL = "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv"

@st.cache_data
def load_data(file_bytes=None):
    if file_bytes is not None:
        from io import BytesIO
        df = pd.read_csv(BytesIO(file_bytes))
    elif DEFAULT_FILE.exists():
        df = pd.read_csv(DEFAULT_FILE)
    else:
        import urllib.request
        urllib.request.urlretrieve(DATA_URL, DEFAULT_FILE)
        df = pd.read_csv(DEFAULT_FILE)
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
    df["tenure_group"] = pd.cut(df["tenure"], bins=[-1, 12, 24, 48, 72], labels=["0–12 months", "13–24 months", "25–48 months", "49–72 months"])
    df["monthly_charge_group"] = pd.cut(df["MonthlyCharges"], bins=4)
    return df

uploaded = st.sidebar.file_uploader("Upload telecom_customers.csv (optional)", type=["csv"])
try:
    df = load_data(uploaded.getvalue() if uploaded else None)
except Exception as e:
    st.error(f"Could not load the dataset. Upload the CSV file or check your internet connection. Details: {e}")
    st.stop()

if "Churn" not in df.columns:
    st.error("The uploaded CSV must contain a 'Churn' column.")
    st.stop()

total = len(df)
churned = int((df["Churn"].astype(str).str.lower() == "yes").sum())
rate = churned / total * 100 if total else 0
retained = total - churned

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total customers", f"{total:,}")
c2.metric("Customers churned", f"{churned:,}")
c3.metric("Customers retained", f"{retained:,}")
c4.metric("Overall churn rate", f"{rate:.2f}%")

st.subheader("Dataset preview")
st.dataframe(df.head(10), use_container_width=True)
st.caption(f"Dataset contains {df.shape[0]:,} rows and {df.shape[1]} columns. Source: IBM Telco Customer Churn sample dataset.")

def churn_table(column):
    result = df.groupby(column, observed=False)["Churn"].apply(
        lambda x: (x.astype(str).str.lower() == "yes").mean() * 100
    ).reset_index(name="Churn rate (%)")
    return result

st.subheader("Churn comparisons")
dimensions = [x for x in ["Contract", "tenure_group", "PaymentMethod", "monthly_charge_group"] if x in df.columns]
tabs = st.tabs(["Contract", "Tenure", "Payment method", "Monthly charges"])
for tab, col in zip(tabs, dimensions):
    with tab:
        table = churn_table(col)
        st.dataframe(table, use_container_width=True)
        fig, ax = plt.subplots(figsize=(8, 4))
        sns.barplot(data=table, x=col, y="Churn rate (%)", ax=ax, color="#4C78A8")
        ax.set_title(f"Churn rate by {col.replace('_', ' ').title()}")
        ax.set_xlabel(col.replace("_", " ").title())
        ax.set_ylabel("Customers churned (%)")
        plt.xticks(rotation=25, ha="right")
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

st.subheader("Three strongest churn factors")
factor_cols = [c for c in ["Contract", "tenure_group", "PaymentMethod", "InternetService", "TechSupport", "OnlineSecurity"] if c in df.columns]
factor_rows = []
for col in factor_cols:
    t = churn_table(col)
    if len(t) >= 2:
        t = t.sort_values("Churn rate (%)")
        low = t.iloc[0]
        high = t.iloc[-1]
        factor_rows.append({
            "Factor": col.replace("_", " ").title(),
            "Highest-risk group": str(high[col]),
            "Highest churn rate": f'{high["Churn rate (%)"]:.1f}%',
            "Lowest-risk group": str(low[col]),
            "Lowest churn rate": f'{low["Churn rate (%)"]:.1f}%',
            "Difference": high["Churn rate (%)"] - low["Churn rate (%)"]
        })
factor_df = pd.DataFrame(factor_rows).sort_values("Difference", ascending=False).head(3)
if not factor_df.empty:
    st.dataframe(factor_df.drop(columns=["Difference"]).round(1), use_container_width=True)
    st.caption("Ranked by the gap between the highest- and lowest-churn categories. These are associations, not proof of cause.")

st.subheader("Practical retention recommendations")
recommendations = [
    "Offer contract-upgrade incentives to month-to-month customers if this group has the highest churn rate.",
    "Create an onboarding and check-in program for customers in the shortest-tenure group.",
    "Review payment friction and offer easy payment options or reminders if a payment method shows elevated churn."
]
for i, item in enumerate(recommendations, 1):
    st.write(f"{i}. {item}")

st.subheader("Download analysis tables")
summary = pd.DataFrame({"Metric": ["Total customers", "Customers churned", "Customers retained", "Overall churn rate (%)"],
                        "Value": [total, churned, retained, round(rate, 2)]})
csv = summary.to_csv(index=False).encode("utf-8")
st.download_button("Download summary CSV", csv, "churn_summary.csv", "text/csv")
st.info("Run the app with: streamlit run app.py")
