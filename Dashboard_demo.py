import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Construction KPI Dashboard", layout="wide")


@st.cache_data
def generate_construction_data(seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    n_customers = 120
    n_leads = 320

    customer_ids = [f"CUST-{i:03d}" for i in range(1, n_customers + 1)]
    # Weight some customers higher to simulate repeat property owners / commercial clients
    weights = rng.pareto(a=2.2, size=n_customers) + 0.5
    weights /= weights.sum()

    project_specs = {
        "Kitchen Remodel": (18000, 55000, 0.34),
        "Bathroom Remodel": (9000, 28000, 0.40),
        "Roof Replacement": (11000, 26000, 0.45),
        "Deck & Patio": (8000, 24000, 0.42),
        "Home Addition": (45000, 120000, 0.25),
        "Siding & Windows": (10000, 30000, 0.38),
    }
    project_types = list(project_specs.keys())
    lead_sources = ["Referral", "Google Search", "Yard Sign", "Repeat Client", "HomeAdvisor"]
    estimators = ["Marcus", "Elena", "Devon"]

    start_date = pd.Timestamp("2025-01-01")
    days_offset = rng.integers(0, 690, size=n_leads)
    lead_dates = start_date + pd.to_timedelta(days_offset, unit="D")

    rows = []
    for idx in range(n_leads):
        cust = rng.choice(customer_ids, p=weights)
        p_type = rng.choice(project_types)
        low, high, base_win_rate = project_specs[p_type]

        quote_amt = round(float(rng.uniform(low, high)), -2)
        source = rng.choice(lead_sources, p=[0.30, 0.25, 0.15, 0.15, 0.15])
        estimator = rng.choice(estimators)

        # Referrals and repeat clients convert higher
        win_prob = base_win_rate + (0.12 if source in ["Referral", "Repeat Client"] else 0.0)
        roll = rng.random()

        if lead_dates[idx] > pd.Timestamp("2026-10-15") and roll > 0.65:
            status = "Pending"
        elif roll < win_prob:
            status = "Won"
        else:
            status = "Lost"

        contract_val = quote_amt if status == "Won" else 0.0

        rows.append(
            {
                "lead_id": f"EST-{1000 + idx}",
                "lead_date": lead_dates[idx],
                "customer_id": cust,
                "project_type": p_type,
                "lead_source": source,
                "estimator": estimator,
                "status": status,
                "quote_amount": quote_amt,
                "contract_value": contract_val,
            }
        )

    df = pd.DataFrame(rows).sort_values("lead_date").reset_index(drop=True)
    return df


def compute_kpis(data: pd.DataFrame, include_pending: bool = False) -> dict:
    won = data[data["status"] == "Won"]
    denominator = data if include_pending else data[data["status"].isin(["Won", "Lost"])]

    conversion_rate = (len(won) / len(denominator) * 100) if len(denominator) > 0 else 0.0
    aov = won["contract_value"].mean() if len(won) > 0 else 0.0

    unique_won_customers = won["customer_id"].nunique()
    clv = (won["contract_value"].sum() / unique_won_customers) if unique_won_customers > 0 else 0.0
    orders_per_cust = (len(won) / unique_won_customers) if unique_won_customers > 0 else 0.0

    return {
        "conversion_rate": conversion_rate,
        "aov": aov,
        "clv": clv,
        "won_count": len(won),
        "closed_count": len(denominator),
        "unique_customers": unique_won_customers,
        "orders_per_cust": orders_per_cust,
    }


df = generate_construction_data()

# --- Session State Initialization ---
if "selected_projects" not in st.session_state:
    st.session_state.selected_projects = sorted(df["project_type"].unique().tolist())
if "selected_estimators" not in st.session_state:
    st.session_state.selected_estimators = sorted(df["estimator"].unique().tolist())
if "include_pending" not in st.session_state:
    st.session_state.include_pending = False


def reset_filters():
    st.session_state.selected_projects = sorted(df["project_type"].unique().tolist())
    st.session_state.selected_estimators = sorted(df["estimator"].unique().tolist())
    st.session_state.include_pending = False


# --- Sidebar Filters ---
st.sidebar.header("Scorecard Filters")
min_d, max_d = df["lead_date"].min().date(), df["lead_date"].max().date()
date_range = st.sidebar.date_input("Estimate Date Range", value=(min_d, max_d), min_value=min_d, max_value=max_d)

st.sidebar.multiselect(
    "Project Type",
    options=sorted(df["project_type"].unique().tolist()),
    key="selected_projects",
)
st.sidebar.multiselect(
    "Estimator",
    options=sorted(df["estimator"].unique().tolist()),
    key="selected_estimators",
)
st.sidebar.toggle("Include Pending Bids in Conversion", key="include_pending")
st.sidebar.button("Reset Filters", on_click=reset_filters)

# --- Filter Application ---
start_sel, end_sel = date_range if len(date_range) == 2 else (min_d, max_d)
filtered = df[
    (df["lead_date"].dt.date >= start_sel)
    & (df["lead_date"].dt.date <= end_sel)
    & (df["project_type"].isin(st.session_state.selected_projects))
    & (df["estimator"].isin(st.session_state.selected_estimators))
]

# Previous period comparison (equal-length window immediately prior)
period_days = max((end_sel - start_sel).days, 1)
prev_end = pd.Timestamp(start_sel) - pd.Timedelta(days=1)
prev_start = prev_end - pd.Timedelta(days=period_days)
prev_filtered = df[
    (df["lead_date"] >= prev_start)
    & (df["lead_date"] <= prev_end)
    & (df["project_type"].isin(st.session_state.selected_projects))
    & (df["estimator"].isin(st.session_state.selected_estimators))
]

curr = compute_kpis(filtered, st.session_state.include_pending)
prev = compute_kpis(prev_filtered, st.session_state.include_pending)

# --- Main Scorecard View ---
st.title("Construction KPI Dashboard")
st.caption(f"Showing {len(filtered)} estimates from {start_sel} to {end_sel}")

k1, k2, k3 = st.columns(3)

conv_delta = curr["conversion_rate"] - prev["conversion_rate"]
k1.metric(
    label="Sales Conversion Rate",
    value=f"{curr['conversion_rate']:.1f}%",
    delta=f"{conv_delta:+.1f} pts vs prior period" if prev["closed_count"] > 0 else None,
    help=f"{curr['won_count']} won out of {curr['closed_count']} estimates",
)

aov_delta = curr["aov"] - prev["aov"]
k2.metric(
    label="Average Order Value (AOV)",
    value=f"${curr['aov']:,.0f}",
    delta=f"${aov_delta:+,.0f} vs prior period" if prev["won_count"] > 0 else None,
    help="Average contract value across won projects",
)

clv_delta = curr["clv"] - prev["clv"]
k3.metric(
    label="Customer Lifetime Value (CLV)",
    value=f"${curr['clv']:,.0f}",
    delta=f"${clv_delta:+,.0f} vs prior period" if prev["unique_customers"] > 0 else None,
    help=f"Avg {curr['orders_per_cust']:.2f} won jobs across {curr['unique_customers']} unique clients",
)

st.divider()

# --- Supporting Breakdowns ---
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Conversion & AOV by Project Type")
    by_type = (
        filtered.groupby("project_type")
        .apply(
            lambda g: pd.Series(
                {
                    "Won Jobs": int((g["status"] == "Won").sum()),
                    "Conversion %": round(
                        (g["status"] == "Won").sum() / max(g["status"].isin(["Won", "Lost"]).sum(), 1) * 100, 1
                    ),
                    "AOV ($)": round(g.loc[g["status"] == "Won", "contract_value"].mean() or 0, 0),
                }
            ),
            include_groups=False,
        )
        .sort_values("AOV ($)", ascending=False)
    )
    st.dataframe(by_type, use_container_width=True)

with col_right:
    st.subheader("Monthly Won Contract Revenue")
    won_monthly = (
        filtered[filtered["status"] == "Won"]
        .assign(month=lambda d: d["lead_date"].dt.to_period("M").dt.to_timestamp())
        .groupby("month")["contract_value"]
        .sum()
    )
    st.bar_chart(won_monthly)

with st.expander("View Raw Estimate Data"):
    st.dataframe(filtered, use_container_width=True)
