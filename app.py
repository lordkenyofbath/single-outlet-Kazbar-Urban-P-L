import streamlit as st
import pandas as pd

# ---------- Core financial engine ----------

def build_monthly_pnl(
    outlet_name: str,
    city: str,
    format_: str,
    floor_area_sqm: float,
    seats: int,
    days_open_per_week: int,
    daily_txn_mature: float,
    avg_ticket: float,
    channel_mix_dinein_pct: float,
    channel_mix_takeaway_pct: float,
    channel_mix_delivery_pct: float,
    cogs_food_pct: float,
    cogs_packaging_pct: float,
    labour_pct: float,
    rent_pct: float,
    utilities_pct: float,
    marketing_pct: float,
    delivery_commission_pct: float,
    other_opex_pct: float,
    capex_initial: float,
    ramp_factor: float,
    days_in_month: int = 30,
):
    """
    Returns a dict with monthly P&L and payback metrics for a single outlet.

    ramp_factor is a decimal (e.g. 0.5 for 50% of mature volume).
    """

    # Effective days open in month (simple: proportion of 7-day week)
    days_open_month = days_in_month * (days_open_per_week / 7)

    # Volume & revenue
    txns_per_day = daily_txn_mature * ramp_factor
    monthly_txns = txns_per_day * days_open_month
    monthly_revenue = monthly_txns * avg_ticket

    # Channel revenues (optional detail)
    dinein_revenue = monthly_revenue * channel_mix_dinein_pct / 100
    takeaway_revenue = monthly_revenue * channel_mix_takeaway_pct / 100
    delivery_revenue = monthly_revenue * channel_mix_delivery_pct / 100

    # COGS
    food_cogs = monthly_revenue * cogs_food_pct / 100
    packaging_cogs = monthly_revenue * cogs_packaging_pct / 100
    total_cogs = food_cogs + packaging_cogs
    gross_profit = monthly_revenue - total_cogs
    gross_margin_pct = (gross_profit / monthly_revenue * 100) if monthly_revenue > 0 else 0

    # Operating expenses
    labour = monthly_revenue * labour_pct / 100
    rent = monthly_revenue * rent_pct / 100
    utilities = monthly_revenue * utilities_pct / 100
    marketing = monthly_revenue * marketing_pct / 100
    delivery_commissions = delivery_revenue * delivery_commission_pct / 100
    other_opex = monthly_revenue * other_opex_pct / 100

    total_opex = labour + rent + utilities + marketing + delivery_commissions + other_opex

    # EBITDA
    ebitda = gross_profit - total_opex
    ebitda_pct = (ebitda / monthly_revenue * 100) if monthly_revenue > 0 else 0

    # Annualised EBITDA & simple payback
    annual_ebitda = ebitda * 12
    payback_years = (capex_initial / annual_ebitda) if annual_ebitda > 0 else None
    payback_months = payback_years * 12 if payback_years is not None else None

    summary = {
        "Outlet name": outlet_name,
        "City": city,
        "Format": format_,
        "Floor area (sqm)": floor_area_sqm,
        "Seats": seats,
        "Days open / week": days_open_per_week,
        "Monthly transactions": monthly_txns,
        "Monthly revenue": monthly_revenue,
        "Dine-in revenue": dinein_revenue,
        "Takeaway revenue": takeaway_revenue,
        "Delivery revenue": delivery_revenue,
        "Food COGS": food_cogs,
        "Packaging COGS": packaging_cogs,
        "Total COGS": total_cogs,
        "Gross profit": gross_profit,
        "Gross margin %": gross_margin_pct,
        "Labour": labour,
        "Rent & occupancy": rent,
        "Utilities": utilities,
        "Marketing": marketing,
        "Delivery commissions": delivery_commissions,
        "Other opex": other_opex,
        "Total opex": total_opex,
        "EBITDA": ebitda,
        "EBITDA %": ebitda_pct,
        "Annual EBITDA": annual_ebitda,
        "Capex (initial)": capex_initial,
        "Payback (months)": payback_months,
    }

    return summary


# ---------- Streamlit app UI ----------

st.set_page_config(
    page_title="Kazbar Urban Outlet P&L",
    layout="wide",
)

st.title("Kazbar Urban – Outlet P&L Model")

st.markdown(
    """
This is a reusable single-outlet financial model for **Kazbar Urban** style fast-casual units.  
Adjust the assumptions in the sidebar to see the impact on revenue, margins and payback.
"""
)

# Sidebar: basic outlet info
st.sidebar.header("Outlet profile")

outlet_name = st.sidebar.text_input("Outlet name", value="Tanjong Pagar Flagship")
city = st.sidebar.text_input("City", value="Singapore")
format_ = st.sidebar.selectbox("Format", ["Flagship", "Standard", "Kiosk"], index=0)
floor_area_sqm = st.sidebar.number_input("Floor area (sqm)", min_value=20.0, max_value=400.0, value=120.0, step=5.0)
seats = st.sidebar.number_input("Seats", min_value=10, max_value=120, value=50, step=5)
days_open_per_week = st.sidebar.slider("Days open per week", min_value=5, max_value=7, value=6)

st.sidebar.header("Demand & pricing")

daily_txn_mature = st.sidebar.slider(
    "Daily transactions (mature)",
    min_value=100,
    max_value=300,
    value=200,
    step=10,
    help="Target 180–220 daily transactions range.",
)

avg_ticket = st.sidebar.slider(
    "Average transaction value",
    min_value=10.0,
    max_value=40.0,
    value=20.0,
    step=0.5,
    help="Target SGD 18–22 average ticket.",
)

st.sidebar.subheader("Channel mix (% of revenue)")
channel_mix_dinein_pct = st.sidebar.slider("Dine-in %", min_value=0, max_value=100, value=60, step=5)
channel_mix_takeaway_pct = st.sidebar.slider("Takeaway %", min_value=0, max_value=100, value=25, step=5)
channel_mix_delivery_pct = st.sidebar.slider("Delivery %", min_value=0, max_value=100, value=15, step=5)

# Normalise channel mix if user doesn't sum to 100
total_mix = channel_mix_dinein_pct + channel_mix_takeaway_pct + channel_mix_delivery_pct
if total_mix == 0:
    channel_mix_dinein_pct, channel_mix_takeaway_pct, channel_mix_delivery_pct = 60, 25, 15
    total_mix = 100

channel_mix_dinein_pct = channel_mix_dinein_pct / total_mix * 100
channel_mix_takeaway_pct = channel_mix_takeaway_pct / total_mix * 100
channel_mix_delivery_pct = channel_mix_delivery_pct / total_mix * 100

st.sidebar.header("Cost assumptions")

cogs_food_pct = st.sidebar.slider(
    "Food & beverage COGS % of revenue",
    min_value=20.0,
    max_value=60.0,
    value=36.0,
    step=0.5,
    help="Target 35–38%.",
)

cogs_packaging_pct = st.sidebar.slider(
    "Packaging & disposables % of revenue",
    min_value=0.0,
    max_value=10.0,
    value=3.0,
    step=0.5,
)

labour_pct = st.sidebar.slider(
    "Labour % of revenue",
    min_value=10.0,
    max_value=40.0,
    value=24.0,
    step=0.5,
)

rent_pct = st.sidebar.slider(
    "Rent & occupancy % of revenue",
    min_value=5.0,
    max_value=25.0,
    value=14.0,
    step=0.5,
)

utilities_pct = st.sidebar.slider(
    "Utilities % of revenue",
    min_value=1.0,
    max_value=10.0,
    value=3.0,
    step=0.5,
)

marketing_pct = st.sidebar.slider(
    "Marketing % of revenue",
    min_value=0.0,
    max_value=10.0,
    value=2.0,
    step=0.5,
)

delivery_commission_pct = st.sidebar.slider(
    "Delivery commission % of delivery revenue",
    min_value=0.0,
    max_value=40.0,
    value=28.0,
    step=1.0,
)

other_opex_pct = st.sidebar.slider(
    "Other opex % of revenue",
    min_value=0.0,
    max_value=15.0,
    value=5.0,
    step=0.5,
)

st.sidebar.header("Capex & ramp")

capex_initial = st.sidebar.number_input(
    "Initial investment (capex)",
    min_value=100000.0,
    max_value=1000000.0,
    value=500000.0,
    step=50000.0,
    help="Typical Kazbar Urban range: SGD 450–550k.",
)

ramp_month = st.sidebar.selectbox(
    "Ramp stage for this view",
    options=["Month 1 (50%)", "Month 2 (75%)", "Month 3 (90%)", "Month 4+ (100%)"],
    index=3,
)

ramp_factors = {
    "Month 1 (50%)": 0.5,
    "Month 2 (75%)": 0.75,
    "Month 3 (90%)": 0.9,
    "Month 4+ (100%)": 1.0,
}
ramp_factor = ramp_factors[ramp_month]

# Run model
results = build_monthly_pnl(
    outlet_name=outlet_name,
    city=city,
    format_=format_,
    floor_area_sqm=floor_area_sqm,
    seats=seats,
    days_open_per_week=days_open_per_week,
    daily_txn_mature=daily_txn_mature,
    avg_ticket=avg_ticket,
    channel_mix_dinein_pct=channel_mix_dinein_pct,
    channel_mix_takeaway_pct=channel_mix_takeaway_pct,
    channel_mix_delivery_pct=channel_mix_delivery_pct,
    cogs_food_pct=cogs_food_pct,
    cogs_packaging_pct=cogs_packaging_pct,
    labour_pct=labour_pct,
    rent_pct=rent_pct,
    utilities_pct=utilities_pct,
    marketing_pct=marketing_pct,
    delivery_commission_pct=delivery_commission_pct,
    other_opex_pct=other_opex_pct,
    capex_initial=capex_initial,
    ramp_factor=ramp_factor,
)

# ---------- Layout: KPI cards ----------

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        label="Monthly revenue",
        value=f"{results['Monthly revenue']:,.0f}",
    )

with col2:
    st.metric(
        label="EBITDA %",
        value=f"{results['EBITDA %']:.1f}%",
        help="Target range 24–27% at maturity.",
    )

with col3:
    st.metric(
        label="Annual EBITDA",
        value=f"{results['Annual EBITDA']:,.0f}",
    )

with col4:
    pb = results["Payback (months)"]
    st.metric(
        label="Payback (months)",
        value=f"{pb:.1f}" if pb is not None else "N/A",
        help="Simple payback = capex / annual EBITDA.",
    )

# ---------- P&L table ----------

st.subheader("Monthly P&L – Outlet Level")

pnl_rows = [
    ("Revenue", "", results["Monthly revenue"], 100.0),
    ("  Dine-in", "", results["Dine-in revenue"], results["Dine-in revenue"] / results["Monthly revenue"] * 100 if results["Monthly revenue"] > 0 else 0),
    ("  Takeaway", "", results["Takeaway revenue"], results["Takeaway revenue"] / results["Monthly revenue"] * 100 if results["Monthly revenue"] > 0 else 0),
    ("  Delivery", "", results["Delivery revenue"], results["Delivery revenue"] / results["Monthly revenue"] * 100 if results["Monthly revenue"] > 0 else 0),
    ("COGS", "", -results["Total COGS"], -results["Total COGS"] / results["Monthly revenue"] * 100 if results["Monthly revenue"] > 0 else 0),
    ("  Food & beverage", "", -results["Food COGS"], -results["Food COGS"] / results["Monthly revenue"] * 100 if results["Monthly revenue"] > 0 else 0),
    ("  Packaging", "", -results["Packaging COGS"], -results["Packaging COGS"] / results["Monthly revenue"] * 100 if results["Monthly revenue"] > 0 else 0),
    ("Gross profit", "", results["Gross profit"], results["Gross margin %"]),
    ("Operating expenses", "", -results["Total opex"], -results["Total opex"] / results["Monthly revenue"] * 100 if results["Monthly revenue"] > 0 else 0),
    ("  Labour", "", -results["Labour"], -results["Labour"] / results["Monthly revenue"] * 100 if results["Monthly revenue"] > 0 else 0),
    ("  Rent & occupancy", "", -results["Rent & occupancy"], -results["Rent & occupancy"] / results["Monthly revenue"] * 100 if results["Monthly revenue"] > 0 else 0),
    ("  Utilities", "", -results["Utilities"], -results["Utilities"] / results["Monthly revenue"] * 100 if results["Monthly revenue"] > 0 else 0),
    ("  Marketing", "", -results["Marketing"], -results["Marketing"] / results["Monthly revenue"] * 100 if results["Monthly revenue"] > 0 else 0),
    ("  Delivery commissions", "", -results["Delivery commissions"], -results["Delivery commissions"] / results["Monthly revenue"] * 100 if results["Monthly revenue"] > 0 else 0),
    ("  Other opex", "", -results["Other opex"], -results["Other opex"] / results["Monthly revenue"] * 100 if results["Monthly revenue"] > 0 else 0),
    ("EBITDA", "", results["EBITDA"], results["EBITDA %"]),
]

pnl_df = pd.DataFrame(pnl_rows, columns=["Line item", "Note", "Amount", "% of revenue"])
pnl_df["Amount"] = pnl_df["Amount"].map(lambda x: f"{x:,.0f}")
pnl_df["% of revenue"] = pnl_df["% of revenue"].map(lambda x: f"{x:.1f}%")

st.dataframe(pnl_df, use_container_width=True)

# ---------- Export ----------

st.subheader("Export")

export_df = pd.DataFrame([results])
st.download_button(
    label="Download monthly P&L (CSV)",
    data=export_df.to_csv(index=False),
    file_name="kazbar_outlet_pnl.csv",
    mime="text/csv",
)
