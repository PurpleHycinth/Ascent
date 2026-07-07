import streamlit as st
import pandas as pd

st.set_page_config(page_title="ASCENT Demo", layout="wide")
st.title("🌍 ASCENT India - GHG Emissions Dashboard (Light Demo)")

st.sidebar.header("Navigation")
page = st.sidebar.radio("Select Page", ["Basic Info", "Scenarios", "Dashboard"])

if page == "Basic Info":
    st.header("Basic Information")
    col1, col2 = st.columns(2)
    
    with col1:
        tier = st.selectbox("Government Tier", ["State", "District", "City", "Village"])
        state = st.text_input("State", "Gujarat")
        district = st.text_input("District", "Gandhinagar")
        city = st.text_input("City", "Gandhinagar")
    
    with col2:
        population = st.number_input("Population", value=1066833)
        area = st.number_input("Area (Sq Km)", value=128.0)
        base_year = st.number_input("Base Year", value=2025)
    
    if st.button("Save Data"):
        st.success("Data saved successfully (Demo)")

elif page == "Scenarios":
    st.header("Emission Scenarios")
    scenario = st.selectbox("Choose Scenario", ["BAU", "E&P", "Ambitious", "Target"])
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Base Year (2025)", "3.06 MtCO₂e")
    with col2:
        st.metric("2030 Projection", "4.72 MtCO₂e", "↑54%")
    with col3:
        st.metric("2050 Projection", "10.87 MtCO₂e", "↑255%")
    
    st.bar_chart({"Energy": 1.2, "Transport": 0.6, "Waste": 1.26})

elif page == "Dashboard":
    st.header("Overall Summary")
    st.info("Light Demo Version")
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Emissions", "3.06 MtCO₂e")
    with col2:
        st.metric("Per Capita", "2.87 tCO₂e/person")
    
    st.subheader("Sector Breakdown")
    data = pd.DataFrame({
        "Sector": ["Building & Energy", "Transport", "Waste"],
        "Emissions (MtCO₂e)": [0.48, 0.06, 2.52]
    })
    st.bar_chart(data.set_index("Sector"))

st.caption("ASCENT Light Demo • Offline Version")