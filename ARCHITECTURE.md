# All-in-One Compliance Suite Architecture

## Shared Core
- **Entity Profile:** Company Name, Sector (Maritime / Manufacturing / General), Reporting Year
- **Universal Activity Log:** Date, Category (Fuel / Electricity / Raw Material), Quantity, Unit, Emission Factor, Total CO2e

## Module 1: Maritime Emissions (MVP)
- Inputs: Vessel IMO, DWT, Distance (NM), Fuel Type (HFO, MGO, LNG, Biofuel), Fuel Consumed (MT), Voyage Scope (EU-EU 100%, EU-NonEU 50%)
- Outputs: Total CO2 (MT), Attained CII, CII Rating (A-E), EU ETS Allowances Needed (EUA), Estimated EUA Cost (€)

## Module 2: EU CBAM Calculator (Next)
- Inputs: Product CN Code, Production Route, Direct Emissions, Indirect Emissions, Carbon Price Paid in Origin Country
- Outputs: Specific Embedded Emissions (tCO2e/t), Net CBAM Certificates Due

## Module 3: ESG & Compliance Workflow (Final)
- Inputs: Scope 1/2/3 Activity Data, Compliance Deadlines (MRV, ETS, CSRD)
- Outputs: Audit-Ready Summary Table & Deadline Tracker
