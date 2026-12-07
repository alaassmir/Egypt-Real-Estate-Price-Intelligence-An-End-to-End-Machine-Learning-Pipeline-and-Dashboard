import streamlit as st
import pandas as pd
import plotly.express as px

# =========================================================
# EGYPT REAL ESTATE — Interactive Market Analytics Dashboard
# =========================================================

st.set_page_config(
    page_title="Egypt Real Estate Analytics",
    page_icon="🏠",
    layout="wide"
)

COLORS = {
    "background": "#0B1220",
    "axes": "#151F32",
    "primary": "#38BDF8",
    "secondary": "#2DD4BF",
    "accent": "#FBBF24",
    "text": "#E2E8F0",
    "muted": "#94A3B8",
}

st.markdown("""
<style>
    .stApp { background-color: #0B1220; color: #E2E8F0; }
    [data-testid="stMetric"] {
        background: #151F32;
        border: 1px solid #263449;
        padding: 18px;
        border-radius: 12px;
    }
    [data-testid="stMetricLabel"] { color: #94A3B8; }
    h1, h2, h3 { color: #E2E8F0; }
    section[data-testid="stSidebar"] { background-color: #111B2D; }
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data(uploaded_file):
    if uploaded_file is not None:
        data = pd.read_csv(uploaded_file)
    else:
        data = pd.read_csv("egypt_real_estate.csv")

    # Normalize numeric columns
    numeric_cols = [
        "price_egp", "area_sqm", "price_per_sqm_egp",
        "bedrooms", "bathrooms", "latitude", "longitude"
    ]
    for col in numeric_cols:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")

    return data


st.title("🏠 EGYPT REAL ESTATE")
st.caption("Interactive Market Analytics Dashboard")

uploaded_file = st.sidebar.file_uploader(
    "Upload cleaned dataset (CSV)",
    type=["csv"]
)

try:
    df = load_data(uploaded_file)
except FileNotFoundError:
    st.info(
        "Upload your cleaned CSV file in the sidebar, "
        "or place it beside app.py with the name egypt_real_estate.csv."
    )
    st.stop()
except Exception as error:
    st.error(f"Could not load dataset: {error}")
    st.stop()

required_columns = [
    "offering_type", "city", "property_type", "price_egp"
]
missing = [col for col in required_columns if col not in df.columns]

if missing:
    st.error(f"Missing required columns: {', '.join(missing)}")
    st.stop()

# Make category fields safe for filtering
for col in ["city", "property_type", "offering_type"]:
    df[col] = df[col].fillna("Unknown").astype(str)

# =========================================================
# SIDEBAR FILTERS
# =========================================================

st.sidebar.header("Dashboard Filters")

cities = ["All"] + sorted(df["city"].unique().tolist())
properties = ["All"] + sorted(df["property_type"].unique().tolist())
offerings = ["All"] + sorted(df["offering_type"].unique().tolist())

selected_city = st.sidebar.selectbox("City", cities)
selected_property = st.sidebar.selectbox("Property", properties)
selected_offering = st.sidebar.selectbox("Type", offerings)

valid_prices = df["price_egp"].dropna()
valid_prices = valid_prices[valid_prices > 0]

if not valid_prices.empty:
    price_min = float(valid_prices.min())
    price_max = float(valid_prices.max())

    if price_min == price_max:
        selected_min, selected_max = price_min, price_max
    else:
        selected_min, selected_max = st.sidebar.slider(
            "Price range (EGP)",
            min_value=price_min,
            max_value=price_max,
            value=(price_min, price_max),
            format="%.0f"
        )
else:
    selected_min, selected_max = 0.0, 0.0

# =========================================================
# FILTER DATA
# =========================================================

filtered = df.copy()

if selected_city != "All":
    filtered = filtered[filtered["city"] == selected_city]

if selected_property != "All":
    filtered = filtered[filtered["property_type"] == selected_property]

if selected_offering != "All":
    filtered = filtered[filtered["offering_type"] == selected_offering]

filtered = filtered[
    filtered["price_egp"].between(selected_min, selected_max)
]

st.markdown(
    f"**Filtered Results:** {len(filtered):,} Listings"
)

if filtered.empty:
    st.warning("No listings match the selected filters.")
    st.stop()

# =========================================================
# KPI CARDS
# =========================================================

sale_count = int((filtered["offering_type"] == "sale").sum())
rent_count = int((filtered["offering_type"] == "rent").sum())
median_price = filtered["price_egp"].median()

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Listings", f"{len(filtered):,}")
k2.metric("Sale Listings", f"{sale_count:,}")
k3.metric("Rent Listings", f"{rent_count:,}")
k4.metric(
    "Median Listed Price",
    f"EGP {median_price:,.0f}" if pd.notna(median_price) else "N/A"
)

st.divider()

# Shared chart theme
def style_chart(fig, height=420):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=COLORS["background"],
        plot_bgcolor=COLORS["axes"],
        font=dict(color=COLORS["text"], family="Arial"),
        title_font_size=17,
        height=height,
        margin=dict(l=25, r=25, t=65, b=35),
        legend_title_text=""
    )
    return fig

sale_rent_colors = {
    "sale": COLORS["primary"],
    "rent": COLORS["secondary"]
}

# =========================================================
# CHART 1 — SALE VS RENT
# =========================================================

left, right = st.columns(2)

with left:
    counts = filtered["offering_type"].value_counts().reset_index()
    counts.columns = ["Offering", "Listings"]

    fig = px.pie(
        counts,
        names="Offering",
        values="Listings",
        hole=0.62,
        title="Sale vs Rent Distribution",
        color="Offering",
        color_discrete_map=sale_rent_colors
    )
    st.plotly_chart(style_chart(fig), use_container_width=True)

# =========================================================
# CHART 2 — TOP CITIES
# =========================================================

with right:
    city_data = (
        filtered["city"].value_counts()
        .head(10).sort_values().reset_index()
    )
    city_data.columns = ["City", "Listings"]

    fig = px.bar(
        city_data,
        x="Listings",
        y="City",
        orientation="h",
        title="Top 10 Cities by Listings",
        color_discrete_sequence=[COLORS["primary"]]
    )
    st.plotly_chart(style_chart(fig), use_container_width=True)

# =========================================================
# CHART 3 — PRICE DISTRIBUTION
# =========================================================

left, right = st.columns(2)

with left:
    price_data = filtered[
        filtered["price_egp"].notna() &
        (filtered["price_egp"] > 0)
    ]

    if not price_data.empty:
        fig = px.histogram(
            price_data,
            x="price_egp",
            color="offering_type",
            log_x=True,
            nbins=50,
            title="Price Distribution (Log Scale)",
            color_discrete_map=sale_rent_colors
        )
        st.plotly_chart(style_chart(fig), use_container_width=True)
    else:
        st.info("No valid prices available for this chart.")

# =========================================================
# CHART 4 — AREA VS PRICE
# =========================================================

with right:
    needed = {"area_sqm", "price_egp"}
    if needed.issubset(filtered.columns):
        scatter_data = filtered[
            filtered["area_sqm"].notna() &
            (filtered["area_sqm"] > 0) &
            filtered["price_egp"].notna() &
            (filtered["price_egp"] > 0)
        ].copy()

        if len(scatter_data) > 3000:
            scatter_data = scatter_data.sample(3000, random_state=42)

        if not scatter_data.empty:
            hover_cols = [
                col for col in ["city", "property_type"]
                if col in scatter_data.columns
            ]
            fig = px.scatter(
                scatter_data,
                x="area_sqm",
                y="price_egp",
                color="offering_type",
                log_y=True,
                title="Property Area vs Price",
                hover_data=hover_cols,
                color_discrete_map=sale_rent_colors,
                opacity=0.65
            )
            st.plotly_chart(style_chart(fig), use_container_width=True)
        else:
            st.info("No valid area and price records for this chart.")
    else:
        st.info("Area column is not available in the dataset.")

# =========================================================
# EXTRA MARKET INSIGHTS
# =========================================================

st.divider()
st.subheader("Additional Market Insights")

left, right = st.columns(2)

with left:
    if "property_type" in filtered.columns:
        property_data = (
            filtered["property_type"].value_counts()
            .head(10).sort_values().reset_index()
        )
        property_data.columns = ["Property Type", "Listings"]

        fig = px.bar(
            property_data,
            x="Listings",
            y="Property Type",
            orientation="h",
            title="Top Property Types",
            color_discrete_sequence=[COLORS["secondary"]]
        )
        st.plotly_chart(style_chart(fig), use_container_width=True)

with right:
    if "price_per_sqm_egp" in filtered.columns:
        sqm_data = filtered[
            filtered["price_per_sqm_egp"].notna() &
            (filtered["price_per_sqm_egp"] > 0)
        ]

        if not sqm_data.empty:
            city_sqm = (
                sqm_data.groupby("city")["price_per_sqm_egp"]
                .median().nlargest(10).sort_values().reset_index()
            )

            fig = px.bar(
                city_sqm,
                x="price_per_sqm_egp",
                y="city",
                orientation="h",
                title="Top Cities by Median Price per SQM",
                labels={
                    "price_per_sqm_egp": "Median EGP / SQM",
                    "city": "City"
                },
                color_discrete_sequence=[COLORS["accent"]]
            )
            st.plotly_chart(style_chart(fig), use_container_width=True)

# =========================================================
# DATA TABLE
# =========================================================

with st.expander("View Filtered Listings"):
    st.dataframe(filtered, use_container_width=True, hide_index=True)

st.caption("Egypt Real Estate Market Analytics | Data Science Project")
