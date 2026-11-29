import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="P&L vs. Cash Flow Executive Dashboard",
    page_icon="📊",
    layout="wide"
)

# Custom CSS for clean KPI card styling
st.markdown(
    """
    <style>
    div[data-testid="metric-container"] {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        padding: 16px 20px;
        border-radius: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- MOCK DATASETS ---
DATA = {
    "Slow-Paying Clients (Cash Lag)": pd.DataFrame({
        "Month": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug"],
        "Revenue": [48000, 52000, 58000, 64000, 70000, 76000, 82000, 88000],
        "COGS": [16000, 17500, 19000, 21000, 23000, 25000, 27000, 29000],
        "OpEx": [22000, 22500, 24000, 25000, 26000, 27500, 28500, 30000],
        "Net_Profit": [10000, 12000, 15000, 18000, 21000, 23500, 26500, 29000],
        "Operating_Cash_Flow": [8500, 9000, 8200, 7500, 6000, 4500, 3200, 2100],
        "Uncollected_AR": [12000, 16500, 24000, 35500, 51000, 70500, 94000, 121000],
    }),
    "Healthy Collections": pd.DataFrame({
        "Month": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug"],
        "Revenue": [48000, 52000, 58000, 64000, 70000, 76000, 82000, 88000],
        "COGS": [16000, 17500, 19000, 21000, 23000, 25000, 27000, 29000],
        "OpEx": [22000, 22500, 24000, 25000, 26000, 27500, 28500, 30000],
        "Net_Profit": [10000, 12000, 15000, 18000, 21000, 23500, 26500, 29000],
        "Operating_Cash_Flow": [9200, 11400, 14100, 17200, 19800, 22400, 25100, 27800],
        "Uncollected_AR": [11000, 11800, 12500, 13200, 14500, 15800, 17000, 18500],
    }),
}

# --- HEADER & CONTROLS ---
st.title("📊 Profit & Loss vs. Operating Cash Flow")
st.caption("Executive Financial Visibility • Identifying when actual cash collected falls behind reported profit")

ctrl_col1, ctrl_col2 = st.columns([2, 1])
with ctrl_col1:
    scenario = st.radio(
        "Select Business Scenario:",
        options=list(DATA.keys()),
        horizontal=True,
    )
with ctrl_col2:
    timeframe = st.selectbox(
        "Waterfall Breakdown Period:",
        options=["YTD Total"] + DATA[scenario]["Month"].tolist(),
    )

df = DATA[scenario]

# --- CALCULATIONS ---
if timeframe == "YTD Total":
    rev = df["Revenue"].sum()
    cogs = df["COGS"].sum()
    opex = df["OpEx"].sum()
    net_profit = df["Net_Profit"].sum()
    ocf = df["Operating_Cash_Flow"].sum()
    ar_balance = df["Uncollected_AR"].iloc[-1]  # Ending AR balance
else:
    row = df[df["Month"] == timeframe].iloc[0]
    rev = row["Revenue"]
    cogs = row["COGS"]
    opex = row["OpEx"]
    net_profit = row["Net_Profit"]
    ocf = row["Operating_Cash_Flow"]
    ar_balance = row["Uncollected_AR"]

gross_profit = rev - cogs
ar_holdback = net_profit - ocf
conversion_ratio = (ocf / net_profit * 100) if net_profit else 0

# --- STATUS BANNER ---
if conversion_ratio < 80:
    st.error(
        f"**⚠️ Cash Lag Alert ({timeframe}):** Cash-to-Profit conversion is **{conversion_ratio:.1f}%**. "
        f"While Net Profit reached **${net_profit:,.0f}**, only **${ocf:,.0f}** in actual cash was collected "
        f"due to **${ar_balance:,.0f}** tied up in unpaid invoices."
    )
else:
    st.success(
        f"**✅ Healthy Cash Alignment ({timeframe}):** Cash-to-Profit conversion is **{conversion_ratio:.1f}%**. "
        f"Operating Cash Flow (**${ocf:,.0f}**) closely tracks Net Profit (**${net_profit:,.0f}**)."
    )

# --- TOP KPI ROW ---
k1, k2, k3, k4 = st.columns(4)
k1.metric(f"Net Profit ({timeframe})", f"${net_profit:,.0f}", f"{(net_profit/rev)*100:.1f}% Net Margin")
k2.metric(
    f"Operating Cash Flow ({timeframe})",
    f"${ocf:,.0f}",
    f"-${ar_holdback:,.0f} vs. Profit",
    delta_color="normal" if conversion_ratio < 80 else "inverse",
    #delta_color="inverse" if conversion_ratio < 80 else "normal",
)
k3.metric(
    "Cash-to-Profit Ratio",
    f"{conversion_ratio:.1f}%",
    "Target: ≥ 80%",
    delta_color="normal" if conversion_ratio < 80 else "inverse",
    #delta_color="off",
)
k4.metric("Uncollected Invoices (AR)", f"${ar_balance:,.0f}", "Ending Balance", delta_color="off")

st.divider()

# --- CHARTS ROW ---
chart_col1, chart_col2 = st.columns(2)

# Chart 1: Monthly Net Profit vs. Operating Cash Flow Line Chart
with chart_col1:
    st.subheader("Monthly Profit vs. Cash Flow Trend")
    fig_line = go.Figure()

    fig_line.add_trace(
        go.Scatter(
            x=df["Month"],
            y=df["Net_Profit"],
            name="Net Profit (P&L)",
            mode="lines+markers",
            line=dict(color="#2563eb", width=3),
            marker=dict(size=8),
            hovertemplate="$%{y:,.0f}<extra>Net Profit</extra>",
        )
    )

    fig_line.add_trace(
        go.Scatter(
            x=df["Month"],
            y=df["Operating_Cash_Flow"],
            name="Operating Cash Flow",
            mode="lines+markers",
            line=dict(color="#dc2626" if conversion_ratio < 80 else "#16a34a", width=3),
            marker=dict(size=8),
            fill="tonexty",
            fillcolor="rgba(220, 38, 38, 0.08)" if conversion_ratio < 80 else "rgba(22, 163, 74, 0.08)",
            hovertemplate="$%{y:,.0f}<extra>Operating Cash</extra>",
        )
    )

    fig_line.update_layout(
        height=400,
        margin=dict(l=10, r=10, t=20, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        yaxis=dict(tickprefix="$", gridcolor="#f1f5f9"),
        xaxis=dict(showgrid=False),
        plot_bgcolor="white",
    )
    st.plotly_chart(fig_line, use_container_width=True)

# Chart 2: P&L-to-Cash Waterfall Bridge
with chart_col2:
    st.subheader(f"P&L-to-Cash Bridge ({timeframe})")
    fig_waterfall = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=["absolute", "relative", "total", "relative", "total", "relative", "total"],
            x=[
                "Revenue",
                "COGS",
                "Gross Profit",
                "OpEx",
                "Net Profit",
                "Uncollected AR",
                "Operating Cash",
            ],
            y=[rev, -cogs, gross_profit, -opex, net_profit, -ar_holdback, ocf],
            text=[
                f"${rev/1000:.0f}k",
                f"-${cogs/1000:.0f}k",
                f"${gross_profit/1000:.0f}k",
                f"-${opex/1000:.0f}k",
                f"${net_profit/1000:.0f}k",
                f"-${ar_holdback/1000:.1f}k",
                f"${ocf/1000:.1f}k",
            ],
            textposition="outside",
            decreasing={"marker": {"color": "#ef4444"}},
            increasing={"marker": {"color": "#3b82f6"}},
            totals={"marker": {"color": "#1e293b"}},
            connector={"line": {"color": "#cbd5e1"}},
        )
    )

    fig_waterfall.update_layout(
        height=400,
        margin=dict(l=10, r=10, t=30, b=10),
        yaxis=dict(tickprefix="$", gridcolor="#f1f5f9", range=[0, rev * 1.15]),
        xaxis=dict(showgrid=False),
        plot_bgcolor="white",
    )
    st.plotly_chart(fig_waterfall, use_container_width=True)

# --- EXPANDABLE DATA TABLE ---
with st.expander("View Underlying Monthly Ledger Summary"):
    display_df = df.copy()
    display_df["Cash_Conversion_%"] = (
        display_df["Operating_Cash_Flow"] / display_df["Net_Profit"] * 100
    ).round(1)
    st.dataframe(
        display_df.style.format({
            "Revenue": "${:,.0f}",
            "COGS": "${:,.0f}",
            "OpEx": "${:,.0f}",
            "Net_Profit": "${:,.0f}",
            "Operating_Cash_Flow": "${:,.0f}",
            "Uncollected_AR": "${:,.0f}",
            "Cash_Conversion_%": "{:.1f}%",
        }),
        use_container_width=True,
        hide_index=True,
    )
