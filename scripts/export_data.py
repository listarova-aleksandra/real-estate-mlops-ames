import os
import json
import pandas as pd
import yaml
from sqlalchemy import create_engine, text
from src.data import ROOT

def main():
    config=yaml.safe_load((ROOT/'params.yaml').read_text())['split']
    engine=create_engine(os.environ['DATABASE_URL'])
    with engine.connect() as conn:
        df=pd.read_sql_query(text('SELECT * FROM housing.houses_clean ORDER BY sale_year, sale_month, property_id'),conn)
    engine.dispose()
    masks={'train':df.sale_year<=config['train_end'],
           'validation':df.sale_year==config['validation_year'],
           'test':df.sale_year==config['test_year']}
    target=ROOT/'data/processed';target.mkdir(parents=True,exist_ok=True)
    ids={}
    for name,mask in masks.items():
        subset=df.loc[mask]
        assert len(subset)>0
        ids[name]=set(subset.property_id)
        subset.to_parquet(target/f'{name}.parquet',index=False)
    assert ids['train'].isdisjoint(ids['test']) and ids['validation'].isdisjoint(ids['test'])
    assert ids['train'].isdisjoint(ids['validation'])
    report={k:len(v) for k,v in ids.items()}
    report.update(test_used_for_tuning=False,id_overlap=0)
    (ROOT/'results/split.json').write_text(json.dumps(report,indent=2))
    print(report)
if __name__=='__main__':main()
