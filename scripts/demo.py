"""Integration checks against the actual Docker API; no TestClient substitutes."""
import json
import os
import time
import requests
import pandas as pd
from catboost import CatBoostRegressor
from src.data import ROOT, features

def main():
    url=os.getenv('API_URL','http://api:8000')
    for i in range(60):
        try:
            if requests.get(url+'/health',timeout=2).status_code==200:break
        except requests.RequestException:pass
        time.sleep(1)
    else:raise RuntimeError('API did not start')
    sample=json.loads((ROOT/'results/example.json').read_text())
    cases=[('standard',sample,200),('cold_start',dict(sample,property_id=9999999999),200),
           ('changed_context',dict(sample,living_area_sqft=sample['living_area_sqft']*1.5),200),
           ('unknown_neighborhood',dict(sample,neighborhood='NewNeighborhood'),200),
           ('invalid_area',dict(sample,living_area_sqft=-1),422)]
    records=[]
    for name,payload,status in cases:
        start=time.perf_counter();response=requests.post(url+'/predict',json=payload,timeout=10)
        assert response.status_code==status,(name,response.text)
        records.append(dict(name=name,request=payload,status=status,response=response.json(),
                            latency_ms=round((time.perf_counter()-start)*1000,3)))
    a,b,c,u=[r['response'] for r in records[:4]]
    assert not a['cold_start'] and b['cold_start']
    assert a['predicted_price_usd']==b['predicted_price_usd']
    assert a['predicted_price_usd']!=c['predicted_price_usd']
    assert 'neighborhood' in u['unknown_categories']
    meta=json.loads((ROOT/'models/metadata.json').read_text())
    model=CatBoostRegressor().load_model(str(ROOT/f"models/{meta['selected']}.cbm"))
    offline=round(float(model.predict(features(pd.DataFrame([sample]),meta['engineered']))[0]),2)
    assert offline==a['predicted_price_usd'],'training-serving skew'
    result={'passed':5,'transport':'HTTP between Docker containers','offline_online_match':True,'scenarios':records}
    (ROOT/'results/api_scenarios.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
