import io
from datetime import datetime

import pandas as pd
import streamlit as st

from engine import recalculate

st.set_page_config(page_title="ASCENT Dashboard", layout="wide")
st.title("🌍 ASCENT India - GHG Emissions Dashboard")

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
if "results" not in st.session_state:
    st.session_state.results = None
if "inputs" not in st.session_state:
    st.session_state.inputs = {}
if "last_run" not in st.session_state:
    st.session_state.last_run = None

st.sidebar.header("Navigation")
page = st.sidebar.radio("Select Page", ["Basic Info", "Scenarios", "Dashboard"])

if st.session_state.results:
    st.sidebar.success(f"Loaded: {st.session_state.inputs.get('city_name', '—')}")
    st.sidebar.caption(f"Last calculated {st.session_state.last_run}")
else:
    st.sidebar.info("No results yet — fill in Basic Info and calculate.")

CLIMATE_ZONES = ["Hot and Dry", "Warm and Humid", "Composite", "Temperate", "Cold"]
TIERS = ["State", "District", "City", "Village"]

# ---------------------------------------------------------------------------
# Page 1 — Basic Info (drives the real Excel model)
# ---------------------------------------------------------------------------
if page == "Basic Info":
    st.header("Basic Information")
    st.caption("These values are written directly into the model and recalculated — this is a real run, not a preview.")

    with st.form("basic_info_form"):
        col1, col2 = st.columns(2)

        with col1:
            tier = st.selectbox("Government Tier", TIERS)
            state = st.text_input("State", "Gujarat")
            district = st.text_input("District", "Gandhinagar")
            city = st.text_input("City / Village Name", "Gandhinagar")
            climate_zone = st.selectbox("Climate Zone (as per NBC 2016)", CLIMATE_ZONES)

        with col2:
            population = st.number_input("Population", value=1066833, min_value=0, step=1000)
            area = st.number_input("Area (Sq Km)", value=128.0, min_value=0.0)
            pop_growth_pct = st.number_input("Annual Population Growth Rate (%)", value=2.0, min_value=0.0, max_value=20.0)
            gdp = st.number_input("GDP (Crore ₹)", value=200.0, min_value=0.0)
            gdp_growth_pct = st.number_input("GDP Growth Rate (%)", value=3.0, min_value=0.0, max_value=20.0)

        col3, col4 = st.columns(2)
        with col3:
            rainfall = st.number_input("Avg. Annual Rainfall (mm/year)", value=1655.0, min_value=0.0)
        with col4:
            min_temp = st.number_input("Avg. Minimum Temperature (°C)", value=35.0)
            max_temp = st.number_input("Avg. Maximum Temperature (°C)", value=40.0)

        submitted = st.form_submit_button("Calculate (may take a minute or two)")

    if submitted:
        inputs = {
            "government_tier": tier,
            "state": state,
            "district": district,
            "city_name": city,
            "area_sqkm": area,
            "population": population,
            "population_growth_rate": pop_growth_pct / 100,
            "avg_annual_rainfall": rainfall,
            "avg_min_temp": min_temp,
            "avg_max_temp": max_temp,
            "climate_zone": climate_zone,
            "gdp_crore": gdp,
            "gdp_growth_rate": gdp_growth_pct / 100,
        }
        with st.spinner("Recalculating the full GHG model in Excel — please wait..."):
            try:
                results = recalculate(inputs)
                st.session_state.results = results
                st.session_state.inputs = inputs
                st.session_state.last_run = datetime.now().strftime("%Y-%m-%d %H:%M")
                st.success("Done — check the Scenarios and Dashboard pages.")
            except Exception as e:
                st.error(f"Recalculation failed: {e}")

# ---------------------------------------------------------------------------
# Page 2 — Scenarios
# ---------------------------------------------------------------------------
elif page == "Scenarios":
    st.header("Emission Scenarios")

    if not st.session_state.results:
        st.warning("Go to 'Basic Info' and click Calculate first.")
    else:
        r = st.session_state.results
        base = r["base_year_total"]

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Base Year", f"{base:.2f} MtCO₂e")
        col2.metric("2030 (BAU)", f"{r['y2030_total']:.2f} MtCO₂e", f"{(r['y2030_total']/base - 1)*100:+.0f}%")
        col3.metric("2040 (BAU)", f"{r['y2040_total']:.2f} MtCO₂e", f"{(r['y2040_total']/base - 1)*100:+.0f}%")
        col4.metric("2050 (BAU)", f"{r['y2050_total']:.2f} MtCO₂e", f"{(r['y2050_total']/base - 1)*100:+.0f}%")

        st.subheader("BAU vs Target Pathway")
        pathway_df = pd.DataFrame(
            {
                "BAU": [base, r["y2030_total"], r["y2040_total"], r["y2050_total"]],
                "Target": [base, r["target_2030"], r["target_2040"], r["target_2050"]],
            },
            index=[2025, 2030, 2040, 2050],
        )
        pathway_df.index.name = "Year"
        st.line_chart(pathway_df)

        st.subheader("Reduction Needed vs BAU")
        reduction_df = pd.DataFrame(
            {
                "Year": [2030, 2040, 2050],
                "BAU (MtCO₂e)": [r["y2030_total"], r["y2040_total"], r["y2050_total"]],
                "Target (MtCO₂e)": [r["target_2030"], r["target_2040"], r["target_2050"]],
            }
        )
        reduction_df["Reduction Needed (MtCO₂e)"] = (
            reduction_df["BAU (MtCO₂e)"] - reduction_df["Target (MtCO₂e)"]
        )
        st.dataframe(reduction_df, use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------------
# Page 3 — Dashboard (sector breakdown + downloads)
# ---------------------------------------------------------------------------
elif page == "Dashboard":
    st.header("Overall Summary")

    if not st.session_state.results:
        st.warning("Go to 'Basic Info' and click Calculate first.")
    else:
        r = st.session_state.results
        population = st.session_state.inputs.get("population", 1) or 1
        per_capita = (r["base_year_total"] * 1_000_000) / population

        col1, col2 = st.columns(2)
        col1.metric("Total Emissions (Base Year)", f"{r['base_year_total']:.2f} MtCO₂e")
        col2.metric("Per Capita", f"{per_capita:.2f} tCO₂e/person")

        sector_df = pd.DataFrame(r["sector_breakdown"])

        st.subheader("Sector Breakdown — Base Year")
        base_chart = sector_df.set_index("sector")[["base_year"]]
        base_chart.columns = ["Emissions (MtCO₂e)"]
        st.bar_chart(base_chart)

        st.subheader("Sector Breakdown Over Time")
        year_chart = sector_df.set_index("sector")[["base_year", "2030", "2040", "2050"]]
        year_chart.columns = ["2025 (Base)", "2030", "2040", "2050"]
        st.bar_chart(year_chart)

        st.subheader("Full Sector Data")
        display_df = sector_df.rename(
            columns={
                "sector": "Sector",
                "base_year": "Base Year (MtCO₂e)",
                "2030": "2030 (MtCO₂e)",
                "2040": "2040 (MtCO₂e)",
                "2050": "2050 (MtCO₂e)",
            }
        )
        st.dataframe(display_df, use_container_width=True, hide_index=True)

        # -------------------------------------------------------------
        # Downloads
        # -------------------------------------------------------------
        st.subheader("Download Results")

        summary_df = pd.DataFrame(
            {
                "Metric": [
                    "City / Village", "State", "District", "Government Tier",
                    "Population", "Area (Sq Km)", "Base Year Total (MtCO₂e)",
                    "2030 BAU (MtCO₂e)", "2040 BAU (MtCO₂e)", "2050 BAU (MtCO₂e)",
                    "2030 Target (MtCO₂e)", "2040 Target (MtCO₂e)", "2050 Target (MtCO₂e)",
                    "Per Capita (tCO₂e/person)",
                ],
                "Value": [
                    st.session_state.inputs.get("city_name"),
                    st.session_state.inputs.get("state"),
                    st.session_state.inputs.get("district"),
                    st.session_state.inputs.get("government_tier"),
                    population,
                    st.session_state.inputs.get("area_sqkm"),
                    round(r["base_year_total"], 3),
                    round(r["y2030_total"], 3),
                    round(r["y2040_total"], 3),
                    round(r["y2050_total"], 3),
                    round(r["target_2030"], 3),
                    round(r["target_2040"], 3),
                    round(r["target_2050"], 3),
                    round(per_capita, 3),
                ],
            }
        )

        dl_col1, dl_col2 = st.columns(2)

        with dl_col1:
            csv_bytes = summary_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "Download Summary (CSV)",
                data=csv_bytes,
                file_name=f"ascent_summary_{st.session_state.inputs.get('city_name', 'city')}.csv",
                mime="text/csv",
            )

        with dl_col2:
            excel_buffer = io.BytesIO()
            with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
                summary_df.to_excel(writer, sheet_name="Summary", index=False)
                display_df.to_excel(writer, sheet_name="Sector Breakdown", index=False)
            st.download_button(
                "Download Full Results (Excel)",
                data=excel_buffer.getvalue(),
                file_name=f"ascent_results_{st.session_state.inputs.get('city_name', 'city')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

st.caption("ASCENT Dashboard • Live Excel-Driven Calculation")