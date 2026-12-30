from datetime import date
from factors import CBAM_DEFAULT_BENCHMARKS, GRID_ELECTRICITY_FACTORS

# Stationary / Corporate Fuel Factors (tCO2e per unit)
CORPORATE_FUEL_FACTORS = {
    "Diesel (Litres)": 0.00268,
    "Petrol / Gasoline (Litres)": 0.00231,
    "Natural Gas (SCM)": 0.00202,
    "LPG (kg)": 0.00298,
}


def calculate_cbam_liability(
    product_category: str,
    imported_mass_tonnes: float,
    actual_direct_see: float | None = None,
    actual_indirect_see: float = 0.0,
    eua_price_eur: float = 70.0,
    carbon_price_paid_origin_eur: float = 0.0,
) -> dict:
    """Calculates EU CBAM embedded emissions and net certificate liability.

    If actual_direct_see is None or <= 0, falls back to EU default benchmark
    values.
    """
    if (
        actual_direct_see is None or actual_direct_see <= 0
    ) and product_category not in CBAM_DEFAULT_BENCHMARKS:
        raise ValueError(
            f"Unsupported CBAM category without actual emissions: {product_category}"
        )

    # Determine Specific Embedded Emissions (SEE in tCO2e per tonne of product)
    if actual_direct_see is not None and actual_direct_see > 0:
        direct_see = actual_direct_see
        methodology = "Actual Verified Data"
    else:
        direct_see = CBAM_DEFAULT_BENCHMARKS[product_category]
        methodology = "EU Default Benchmark"

    total_see = direct_see + actual_indirect_see
    total_embedded_emissions_tco2e = imported_mass_tonnes * total_see

    # Gross CBAM certificates required (1 certificate = 1 tCO2e)
    gross_certificates = round(total_embedded_emissions_tco2e, 2)
    gross_cost_eur = gross_certificates * eua_price_eur

    # Deduction for carbon price already paid in country of origin
    origin_credit_eur = imported_mass_tonnes * carbon_price_paid_origin_eur
    net_cost_eur = max(0.0, gross_cost_eur - origin_credit_eur)
    net_certificates_equivalent = (
        round(net_cost_eur / eua_price_eur, 2) if eua_price_eur > 0 else 0.0
    )

    return {
        "product_category": product_category,
        "methodology": methodology,
        "imported_mass_tonnes": round(imported_mass_tonnes, 2),
        "specific_embedded_emissions_tco2e_per_t": round(total_see, 3),
        "total_embedded_emissions_tco2e": round(
            total_embedded_emissions_tco2e, 2
        ),
        "gross_certificates": gross_certificates,
        "net_certificates_due": net_certificates_equivalent,
        "estimated_cbam_cost_eur": round(net_cost_eur, 2),
    }


def calculate_corporate_ghg(
    fuel_type: str,
    fuel_quantity: float,
    grid_region: str,
    electricity_mwh: float,
) -> dict:
    """Calculates basic Corporate Scope 1 (fuel) and Scope 2 (purchased electricity) GHG emissions."""
    fuel_factor = CORPORATE_FUEL_FACTORS.get(fuel_type, 0.0)
    grid_factor = GRID_ELECTRICITY_FACTORS.get(grid_region, 0.0)

    scope_1_tco2e = fuel_quantity * fuel_factor
    scope_2_tco2e = electricity_mwh * grid_factor
    total_ghg_tco2e = scope_1_tco2e + scope_2_tco2e

    return {
        "scope_1_fuel_type": fuel_type,
        "scope_1_tco2e": round(scope_1_tco2e, 3),
        "scope_2_grid_region": grid_region,
        "scope_2_tco2e": round(scope_2_tco2e, 3),
        "total_scope_1_2_tco2e": round(total_ghg_tco2e, 3),
    }


def get_compliance_deadlines(year: int = 2027) -> list[dict]:
    """Returns key annual regulatory compliance milestones for Maritime & EU CBAM."""
    today = date.today()
    milestones = [
        {
            "framework": "IMO DCS & EU MRV",
            "task": "Submit verified Annual Emissions Report to Verifier / Administering Authority",
            "due_date": date(year, 3, 31),
        },
        {
            "framework": "EU MRV (THETIS-MRV)",
            "task": "Submit verified Emissions Report to European Commission & Flag State",
            "due_date": date(year, 4, 30),
        },
        {
            "framework": "EU CBAM",
            "task": "Submit Annual CBAM Declaration & Surrender CBAM Certificates",
            "due_date": date(year, 5, 31),
        },
        {
            "framework": "FuelEU Maritime",
            "task": "Record Verified FuelEU Compliance Balance in FuelEU Database",
            "due_date": date(year, 6, 30),
        },
        {
            "framework": "EU ETS (Maritime)",
            "task": "Surrender EU Allowances (EUAs) in MOHA Registry for Prior Year Emissions",
            "due_date": date(year, 9, 30),
        },
    ]

    for item in milestones:
        days_left = (item["due_date"] - today).days
        item["days_remaining"] = days_left
        item["status"] = "Overdue" if days_left < 0 else "Upcoming"
        item["due_date_str"] = item["due_date"].strftime("%Y-%m-%d")

    return milestones


# Quick self-test block
if __name__ == "__main__":
    print("--- CBAM Test ---")
    cbam_sample = calculate_cbam_liability(
        product_category="Iron & Steel (Crude Steel)",
        imported_mass_tonnes=1000.0,
        eua_price_eur=72.0,
        carbon_price_paid_origin_eur=5.0,
    )
    for k, v in cbam_sample.items():
        print(f"{k}: {v}")

    print("\n--- Corporate Scope 1 & 2 Test ---")
    esg_sample = calculate_corporate_ghg(
        fuel_type="Diesel (Litres)",
        fuel_quantity=5000.0,
        grid_region="India (CEA Grid Average)",
        electricity_mwh=120.0,
    )
    for k, v in esg_sample.items():
        print(f"{k}: {v}")
