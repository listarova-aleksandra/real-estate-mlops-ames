"""Serve the same engineered features and CatBoost artifact as the offline job."""
from contextlib import asynccontextmanager
import json
import joblib
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from src.data import ROOT,features,CATEGORICAL

class House(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
    property_id:int=Field(gt=0)
    living_area_sqft:float=Field(gt=0,le=10000)
    lot_area_sqft:float=Field(gt=0,le=300000)
    year_built:int=Field(ge=1800,le=2010)
    overall_quality:int=Field(ge=1,le=10)
    overall_condition:int=Field(ge=1,le=10)
    full_bath:int=Field(ge=0,le=10)
    half_bath:int=Field(ge=0,le=10)
    bedrooms:int=Field(ge=0,le=15)
    rooms:int=Field(ge=1,le=30)
    garage_cars:float=Field(ge=0,le=10)
    garage_area_sqft:float=Field(ge=0,le=5000)
    basement_area_sqft:float=Field(ge=0,le=7000)
    neighborhood:str=Field(min_length=1,max_length=100)
    building_type:str=Field(min_length=1,max_length=100)
    house_style:str=Field(min_length=1,max_length=100)
    kitchen_quality:str=Field(min_length=1,max_length=100)
    central_air:str=Field(min_length=1,max_length=100)

@asynccontextmanager
async def lifespan(app):
    app.state.meta=json.loads((ROOT/'models/metadata.json').read_text())
    app.state.model=CatBoostRegressor().load_model(str(ROOT/f"models/{app.state.meta['selected']}.cbm"))
    app.state.median=joblib.load(ROOT/'models/median.joblib')
    yield

app=FastAPI(title='Ames House Price',description='Educational model of 2006-2010 US sales. Prices in USD; areas in square feet.',lifespan=lifespan)
@app.get('/health')
def health():
    return {'status':'ok','model':app.state.meta['selected'],'version':app.state.meta['registered_version']}
@app.post('/predict')
def predict(house:House):
    row=house.model_dump();meta=app.state.meta
    x=features(pd.DataFrame([row]),meta['engineered'])
    value=float(app.state.model.predict(x)[0])
    fallback=not np.isfinite(value) or value<=0
    if fallback:value=float(app.state.median.predict(features(pd.DataFrame([row])))[0])
    if not np.isfinite(value) or value<=0:raise HTTPException(503,'No valid prediction')
    unseen=[c for c in CATEGORICAL if row[c] not in meta['categories'][c]]
    return {'property_id':house.property_id,'predicted_price_usd':round(value,2),
            'cold_start':house.property_id not in meta['known_ids'],
            'unknown_categories':unseen,'fallback_used':fallback,'model':meta['selected']}
