import streamlit as st
import pandas as pd

from factors import (
    MARITIME_FUEL_FACTORS,
    GRID_ELECTRICITY_FACTORS,
    CBAM_DEFAULT_BENCHMARKS,
)
from engine_maritime import calculate_voyage_emissions
from engine_cbam_esg import (
    CORPORATE_FUEL_FACTORS,
    calculate_cbam_liability,
    calculate_corporate_ghg,
    get_compliance_deadlines,
)
from db import fetch_voyage_history, save_voyage_record
# Page Configuration
st.set_page_config(
    page_title="Carbon & ESG Compliance Suite",
    page_icon="🌍",
    layout="wide",
)

# Sidebar Navigation & Global Settings
st.sidebar.title("🌍 Compliance Suite")
st.sidebar.caption("All-in-One Maritime, CBAM & ESG Platform")

module = st.sidebar.radio(
    "Select Module",
    [
        "1. Maritime Emissions & EU ETS",
        "2. EU CBAM Liability Estimator",
        "3. Corporate ESG & Deadlines",
    ],
)

st.sidebar.divider()
eua_price = st.sidebar.number_input(
    "EU Carbon Price (€ / EUA)",
    min_value=10.0,
    max_value=250.0,
    value=70.0,
    step=1.0,
)
reporting_year = st.sidebar.selectbox("Reporting Year", [2026, 2027, 2025], index=0)

# ==========================================
# MODULE 1: MARITIME EMISSIONS & EU ETS
# ==========================================
if module == "1. Maritime Emissions & EU ETS":
    st.title("🚢 Maritime Emissions, CII & EU ETS Calculator")
    st.markdown(
        "Calculate voyage or annual **CO₂ emissions**, **EU ETS allowances (EUA)**, and **IMO CII ratings**."
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        vessel_name = st.text_input("Vessel Name / IMO", value="MT. BHARAT (IMO 9253595)")
        vessel_type = st.selectbox(
            "Vessel Type", ["Tanker", "Bulk Carrier", "Container Ship"]
        )
    with col2:
        dwt = st.number_input("Deadweight Tonnage (DWT)", min_value=1000.0, value=50000.0, step=1000.0)
        distance_nm = st.number_input("Distance Sailed (NM)", min_value=1.0, value=3200.0, step=100.0)
    with col3:
        fuel_type = st.selectbox("Fuel Type", list(MARITIME_FUEL_FACTORS.keys()))
        fuel_consumed = st.number_input("Fuel Consumed (MT)", min_value=0.1, value=450.0, step=10.0)
        voyage_scope = st.selectbox(
            "EU ETS Voyage Scope",
            ["Intra-EU (100%)", "Extra-EU (50%)", "Non-EU (0%)"],
        )

    result = calculate_voyage_emissions(
        fuel_type=fuel_type,
        fuel_consumed_mt=fuel_consumed,
        distance_nm=distance_nm,
        dwt=dwt,
        vessel_type=vessel_type,
        voyage_scope=voyage_scope,
        eua_price_eur=eua_price,
        reporting_year=reporting_year,
    )

    st.divider()
    st.subheader(f"Compliance Summary: {vessel_name}")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total CO₂ Emitted", f"{result['total_co2_mt']:,.2f} MT")
    m2.metric("EU ETS Covered CO₂", f"{result['ets_co2_mt']:,.2f} MT", f"{result['eua_allowances']:,} EUAs")
    m3.metric("Estimated ETS Cost", f"€ {result['estimated_ets_cost_eur']:,.2f}")
    m4.metric(
        "CII Rating",
        f"Grade {result['cii_rating']}",
        f"Attained: {result['attained_cii']} vs Req: {result['required_cii']}",
    )

    # Bar chart comparison: Total CO2 vs ETS Covered CO2
    chart_df = pd.DataFrame(
        {
            "Category": ["Total Voyage CO₂ (MT)", "EU ETS Covered CO₂ (MT)"],
            "Tonnes": [result["total_co2_mt"], result["ets_co2_mt"]],
        }
    ).set_index("Category")
    st.bar_chart(chart_df)

    # Downloadable Report
    export_df = pd.DataFrame([{"Vessel": vessel_name, **result}])
    st.download_button(
        label="📥 Download Maritime Compliance Report (CSV)",
        data=export_df.to_csv(index=False).encode("utf-8"),
        file_name=f"maritime_emissions_{reporting_year}.csv",
        mime="text/csv",
    )
    # --- DAY 5 ADD-ON: BULK FLEET VOYAGE UPLOADER ---
    st.divider()
    st.subheader("📂 Bulk Fleet Voyage Processor (CSV / Excel)")
    st.markdown(
        "Upload a multi-vessel noon/voyage summary sheet to calculate fleet-wide **CO₂, EU ETS, and CII ratings** in one click."
    )

    # 1. Provide a downloadable sample template so users match exact column headers
    template_df = pd.DataFrame(
        [
            {
                "Vessel_Name": "MT. BHARAT",
                "Vessel_Type": "Tanker",
                "DWT": 50000,
                "Distance_NM": 3200,
                "Fuel_Type": "HFO (Heavy Fuel Oil)",
                "Fuel_Consumed_MT": 450,
                "Voyage_Scope": "Intra-EU (100%)",
            },
            {
                "Vessel_Name": "MV. OASIS STAR",
                "Vessel_Type": "Bulk Carrier",
                "DWT": 75000,
                "Distance_NM": 4800,
                "Fuel_Type": "MDO / MGO (Marine Gas Oil)",
                "Fuel_Consumed_MT": 380,
                "Voyage_Scope": "Extra-EU (50%)",
            },
        ]
    )

    st.download_button(
        label="📄 Download Sample Fleet Template (CSV)",
        data=template_df.to_csv(index=False).encode("utf-8"),
        file_name="fleet_voyage_template.csv",
        mime="text/csv",
    )

    # 2. File uploader for CSV or Excel
    uploaded_file = st.file_uploader(
        "Upload Completed Fleet Log (.csv or .xlsx)", type=["csv", "xlsx"]
    )

    if uploaded_file is not None:
        try:
            if uploaded_file.name.endswith(".csv"):
                fleet_df = pd.read_csv(uploaded_file)
            else:
                fleet_df = pd.read_excel(uploaded_file)

            processed_rows = []
            for _, row in fleet_df.iterrows():
                calc = calculate_voyage_emissions(
                    fuel_type=str(row["Fuel_Type"]),
                    fuel_consumed_mt=float(row["Fuel_Consumed_MT"]),
                    distance_nm=float(row["Distance_NM"]),
                    dwt=float(row["DWT"]),
                    vessel_type=str(row.get("Vessel_Type", "Tanker")),
                    voyage_scope=str(row.get("Voyage_Scope", "Intra-EU (100%)")),
                    eua_price_eur=eua_price,
                    reporting_year=reporting_year,
                )
                processed_rows.append({"Vessel_Name": row["Vessel_Name"], **calc})

            results_df = pd.DataFrame(processed_rows)

            # Fleet-wide KPI Summary
            f1, f2, f3 = st.columns(3)
            f1.metric("Total Fleet CO₂", f"{results_df['total_co2_mt'].sum():,.2f} MT")
            f2.metric("Total EUAs Required", f"{results_df['eua_allowances'].sum():,} EUAs")
            f3.metric("Total Fleet ETS Liability", f"€ {results_df['estimated_ets_cost_eur'].sum():,.2f}")

            st.dataframe(results_df, use_container_width=True, hide_index=True)

            st.download_button(
                label="📥 Download Full Fleet Audit Report (CSV)",
                data=results_df.to_csv(index=False).encode("utf-8"),
                file_name=f"fleet_audit_report_{reporting_year}.csv",
                mime="text/csv",
            )
        except Exception as e:
            st.error(f"Error processing file. Please ensure columns match the sample template. Details: {e}")

# ==========================================
# MODULE 2: EU CBAM LIABILITY ESTIMATOR
# ==========================================
elif module == "2. EU CBAM Liability Estimator":
    st.title("🏭 EU CBAM Embedded Emissions & Certificate Estimator")
    st.markdown(
        "Estimate **Specific Embedded Emissions (SEE)** and net **CBAM certificate costs** for exports to the EU."
    )

    c1, c2 = st.columns(2)
    with c1:
        product_cat = st.selectbox(
            "CBAM Product Sector", list(CBAM_DEFAULT_BENCHMARKS.keys())
        )
        imported_mass = st.number_input(
            "Exported / Imported Quantity (Tonnes)", min_value=1.0, value=1000.0, step=50.0
        )
        origin_carbon_price = st.number_input(
            "Carbon Price Paid in Origin Country (€/tCO₂e)", min_value=0.0, value=0.0, step=1.0
        )
    with c2:
        use_actual = st.checkbox("Use Verified Actual Direct Emissions (instead of EU Default)")
        actual_direct = 0.0
        if use_actual:
            actual_direct = st.number_input(
                "Actual Direct SEE (tCO₂e / tonne product)", min_value=0.01, value=1.50, step=0.05
            )
        actual_indirect = st.number_input(
            "Indirect Electricity SEE (tCO₂e / tonne product)", min_value=0.0, value=0.15, step=0.05
        )

    cbam_res = calculate_cbam_liability(
        product_category=product_cat,
        imported_mass_tonnes=imported_mass,
        actual_direct_see=actual_direct if use_actual else None,
        actual_indirect_see=actual_indirect,
        eua_price_eur=eua_price,
        carbon_price_paid_origin_eur=origin_carbon_price,
    )

    st.divider()
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Methodology", cbam_res["methodology"])
    k2.metric("Specific Embedded Emissions", f"{cbam_res['specific_embedded_emissions_tco2e_per_t']} tCO₂e/t")
    k3.metric("Net CBAM Certificates", f"{cbam_res['net_certificates_due']:,.2f}")
    k4.metric("Estimated CBAM Liability", f"€ {cbam_res['estimated_cbam_cost_eur']:,.2f}")

    st.download_button(
        label="📥 Download CBAM Summary (CSV)",
        data=pd.DataFrame([cbam_res]).to_csv(index=False).encode("utf-8"),
        file_name=f"cbam_estimate_{reporting_year}.csv",
        mime="text/csv",
    )

# ==========================================
# MODULE 3: CORPORATE ESG & DEADLINES
# ==========================================
elif module == "3. Corporate ESG & Deadlines":
    st.title("📊 Corporate Scope 1 & 2 GHG Inventory + Regulatory Calendar")

    col_left, col_right = st.columns(2)
    with col_left:
        st.subheader("Scope 1: Direct Fuel Combustion")
        corp_fuel = st.selectbox("Fuel Type", list(CORPORATE_FUEL_FACTORS.keys()))
        corp_fuel_qty = st.number_input("Fuel Quantity Consumed", min_value=0.0, value=5000.0, step=100.0)

    with col_right:
        st.subheader("Scope 2: Purchased Electricity")
        grid_region = st.selectbox("Electricity Grid Region", list(GRID_ELECTRICITY_FACTORS.keys()))
        elec_mwh = st.number_input("Electricity Consumed (MWh)", min_value=0.0, value=120.0, step=10.0)

    ghg_res = calculate_corporate_ghg(
        fuel_type=corp_fuel,
        fuel_quantity=corp_fuel_qty,
        grid_region=grid_region,
        electricity_mwh=elec_mwh,
    )

    st.divider()
    g1, g2, g3 = st.columns(3)
    g1.metric("Scope 1 Emissions", f"{ghg_res['scope_1_tco2e']:,.2f} tCO₂e")
    g2.metric("Scope 2 Emissions", f"{ghg_res['scope_2_tco2e']:,.2f} tCO₂e")
    g3.metric("Total Scope 1 + 2 Footprint", f"{ghg_res['total_scope_1_2_tco2e']:,.2f} tCO₂e")

    st.divider()
    st.subheader(f"🗓️ Regulatory Compliance Calendar ({reporting_year})")
    deadlines = get_compliance_deadlines(year=reporting_year)
    deadlines_df = pd.DataFrame(deadlines)[
        ["framework", "task", "due_date_str", "days_remaining", "status"]
    ].rename(
        columns={
            "framework": "Regulation",
            "task": "Compliance Milestone",
            "due_date_str": "Due Date",
            "days_remaining": "Days Left",
            "status": "Status",
        }
    )
    st.dataframe(deadlines_df, use_container_width=True, hide_index=True)
