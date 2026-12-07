"""Airflow tasks store data in PostgreSQL, not DataFrame objects in XCom."""
import os
import json
import pandas as pd
from sqlalchemy import create_engine, text
from src.data import ROOT, MAPPING, CATEGORICAL, NUMERIC
from scripts.download_data import download

def ingest():
    data=pd.read_csv(download(),sep='\t')
    assert len(data)==2930 and set(MAPPING)<=set(data.columns)
    engine=create_engine(os.environ['DATABASE_URL'])
    with engine.begin() as conn:
        conn.execute(text('CREATE SCHEMA IF NOT EXISTS housing'))
        data.to_sql('houses_raw',conn,schema='housing',if_exists='replace',index=False)
    engine.dispose()
    print(f'Loaded {len(data)} rows into housing.houses_raw')

def clean():
    engine=create_engine(os.environ['DATABASE_URL'])
    with engine.connect() as conn:
        raw=pd.read_sql_query(text('SELECT * FROM housing.houses_raw'),conn)
    data=raw[list(MAPPING)].rename(columns=MAPPING)
    # No target-based quantile filtering on the full sample; retain expensive houses.
    data=data.drop_duplicates('property_id').copy()
    for c in NUMERIC+['price','sale_year','sale_month','property_id']:
        data[c]=pd.to_numeric(data[c],errors='coerce')
    valid=(data.price>0)&(data.living_area_sqft>0)&data.sale_year.between(2006,2010)&data.sale_month.between(1,12)
    data=data.loc[valid].copy()
    for c in CATEGORICAL: data[c]=data[c].fillna('Unknown').astype(str)
    data=data.sort_values(['sale_year','sale_month','property_id']).reset_index(drop=True)
    with engine.begin() as conn:
        data.to_sql('houses_clean',conn,schema='housing',if_exists='replace',index=False)
        conn.execute(text('ALTER TABLE housing.houses_clean ADD PRIMARY KEY (property_id)'))
    engine.dispose()
    result={'raw_rows':len(raw),'clean_rows':len(data),'removed_rows':len(raw)-len(data),
            'sales_by_year':{str(k):int(v) for k,v in data.sale_year.value_counts().sort_index().items()}}
    (ROOT/'results/etl.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result))
