from factors import MARITIME_FUEL_FACTORS

# Standard IMO CII Reference Line parameters (Simplified for MVP - e.g., Tanker / Bulk Carrier)
CII_REFERENCE_PARAMS = {
    "Tanker": {"a": 5247, "c": 0.610},
    "Bulk Carrier": {"a": 4745, "c": 0.622},
    "Container Ship": {"a": 1984, "c": 0.489},
}

# IMO CII Reduction Factors (Z%) relative to 2019
CII_Z_FACTORS = {
    2024: 0.07,
    2025: 0.09,
    2026: 0.11,
}

# Rating boundaries (dd vectors - simplified average thresholds)
CII_RATING_THRESHOLDS = {
    "A": 0.85,  # Superior
    "B": 0.94,  # Lower
    "C": 1.06,  # Moderate
    "D": 1.18,  # Inferior (anything above 1.18 is E)
}


def calculate_voyage_emissions(
    fuel_type: str,
    fuel_consumed_mt: float,
    distance_nm: float,
    dwt: float,
    vessel_type: str = "Tanker",
    voyage_scope: str = "Intra-EU (100%)",
    eua_price_eur: float = 70.0,
    reporting_year: int = 2026,
) -> dict:
    """Calculates CO2 emissions, EU ETS allowances/cost, and CII rating for a voyage or period."""
    if fuel_type not in MARITIME_FUEL_FACTORS:
        raise ValueError(f"Unsupported fuel type: {fuel_type}")

    factor_data = MARITIME_FUEL_FACTORS[fuel_type]
    co2_factor = factor_data["co2_factor"]
    lcv = factor_data["lcv"]

    # 1. Total CO2 & Energy
    total_co2_mt = fuel_consumed_mt * co2_factor
    total_energy_mj = fuel_consumed_mt * lcv * 1_000_000  # Convert TJ to MJ

    # 2. EU ETS Scope Multiplier (2026 = 100% phase-in of covered emissions)
    scope_map = {
        "Intra-EU (100%)": 1.00,
        "Extra-EU (50%)": 0.50,
        "Non-EU (0%)": 0.00,
    }
    scope_multiplier = scope_map.get(voyage_scope, 0.0)
    ets_co2_mt = total_co2_mt * scope_multiplier
    eua_allowances = round(ets_co2_mt)  # 1 EUA = 1 metric ton CO2
    estimated_ets_cost_eur = eua_allowances * eua_price_eur

    # 3. CII Calculation (AER = grams CO2 / (DWT * Distance))
    if dwt > 0 and distance_nm > 0:
        attained_cii = (total_co2_mt * 1_000_000) / (dwt * distance_nm)
    else:
        attained_cii = 0.0

    # Required CII
    params = CII_REFERENCE_PARAMS.get(
        vessel_type, CII_REFERENCE_PARAMS["Tanker"]
    )
    ref_cii = params["a"] * (dwt ** -params["c"]) if dwt > 0 else 0.0
    z_factor = CII_Z_FACTORS.get(reporting_year, 0.11)
    required_cii = ref_cii * (1 - z_factor)

    # CII Ratio & Rating
    cii_ratio = attained_cii / required_cii if required_cii > 0 else 0.0
    if cii_ratio == 0:
        cii_rating = "N/A"
    elif cii_ratio <= CII_RATING_THRESHOLDS["A"]:
        cii_rating = "A"
    elif cii_ratio <= CII_RATING_THRESHOLDS["B"]:
        cii_rating = "B"
    elif cii_ratio <= CII_RATING_THRESHOLDS["C"]:
        cii_rating = "C"
    elif cii_ratio <= CII_RATING_THRESHOLDS["D"]:
        cii_rating = "D"
    else:
        cii_rating = "E"

    return {
        "fuel_type": fuel_type,
        "fuel_consumed_mt": round(fuel_consumed_mt, 2),
        "total_co2_mt": round(total_co2_mt, 2),
        "total_energy_gj": round(total_energy_mj / 1000, 2),
        "voyage_scope": voyage_scope,
        "ets_co2_mt": round(ets_co2_mt, 2),
        "eua_allowances": eua_allowances,
        "estimated_ets_cost_eur": round(estimated_ets_cost_eur, 2),
        "attained_cii": round(attained_cii, 3),
        "required_cii": round(required_cii, 3),
        "cii_ratio": round(cii_ratio, 3),
        "cii_rating": cii_rating,
    }


# Quick self-test block
if __name__ == "__main__":
    sample = calculate_voyage_emissions(
        fuel_type="HFO (Heavy Fuel Oil)",
        fuel_consumed_mt=450.0,
        distance_nm=3200.0,
        dwt=50000.0,
        vessel_type="Tanker",
        voyage_scope="Extra-EU (50%)",
        eua_price_eur=72.5,
    )
    for key, val in sample.items():
        print(f"{key}: {val}")
