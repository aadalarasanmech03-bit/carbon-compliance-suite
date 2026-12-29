# Standard Emission Factors (Base Dictionary)

MARITIME_FUEL_FACTORS = {
    "HFO (Heavy Fuel Oil)": {"co2_factor": 3.114, "lcv": 0.0402},
    "LFO (Light Fuel Oil)": {"co2_factor": 3.151, "lcv": 0.0412},
    "MDO / MGO (Marine Gas Oil)": {"co2_factor": 3.206, "lcv": 0.0427},
    "LNG (Liquefied Natural Gas)": {"co2_factor": 2.750, "lcv": 0.0480},
}

GRID_ELECTRICITY_FACTORS = {
    "India (CEA Grid Average)": 0.716,  # tCO2/MWh
    "EU Average": 0.251,
}

CBAM_DEFAULT_BENCHMARKS = {
    "Iron & Steel (Crude Steel)": 1.85,  # tCO2e per ton product
    "Aluminium (Unwrought)": 6.70,
    "Cement Clinker": 0.85,
}
