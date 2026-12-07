"""Ames schema: explicit predictors available before a sale, shared with serving."""
from pathlib import Path
import pandas as pd
ROOT = Path('/workspace') if Path('/workspace/params.yaml').exists() else Path(__file__).resolve().parents[1]
MAPPING = {
 'PID':'property_id','Yr Sold':'sale_year','Mo Sold':'sale_month','SalePrice':'price',
 'Gr Liv Area':'living_area_sqft','Lot Area':'lot_area_sqft','Year Built':'year_built',
 'Overall Qual':'overall_quality','Overall Cond':'overall_condition',
 'Full Bath':'full_bath','Half Bath':'half_bath','Bedroom AbvGr':'bedrooms',
 'TotRms AbvGrd':'rooms','Garage Cars':'garage_cars','Garage Area':'garage_area_sqft',
 'Total Bsmt SF':'basement_area_sqft','Neighborhood':'neighborhood',
 'Bldg Type':'building_type','House Style':'house_style','Kitchen Qual':'kitchen_quality',
 'Central Air':'central_air'}
CATEGORICAL = ['neighborhood','building_type','house_style','kitchen_quality','central_air']
NUMERIC = ['living_area_sqft','lot_area_sqft','year_built','overall_quality',
 'overall_condition','full_bath','half_bath','bedrooms','rooms','garage_cars',
 'garage_area_sqft','basement_area_sqft']
BASE = NUMERIC + CATEGORICAL
DERIVED = ['total_usable_area_sqft', 'bathrooms_weighted']

def features(df, engineered=True):
    out = df[BASE].copy()
    for col in NUMERIC: out[col] = pd.to_numeric(out[col],errors='coerce')
    for col in CATEGORICAL: out[col] = out[col].fillna('Unknown').astype(str)
    if engineered:
        out['total_usable_area_sqft'] = out.living_area_sqft + out.basement_area_sqft.fillna(0)
        out['bathrooms_weighted'] = out.full_bath + .5*out.half_bath
    return out
