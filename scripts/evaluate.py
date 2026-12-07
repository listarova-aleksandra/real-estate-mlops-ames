"""Held-out 2010 sales: evaluation after model selection, no retuning."""
import json
import joblib
import numpy as np
import pandas as pd
import mlflow
from catboost import CatBoostRegressor
from sklearn.metrics import mean_absolute_error,mean_squared_error,mean_absolute_percentage_error
from src.data import ROOT,features

def main():
    df=pd.read_parquet(ROOT/'data/processed/test.parquet')
    meta=json.loads((ROOT/'models/metadata.json').read_text())
    report={}
    for name in ['median','catboost_default','catboost_tuned']:
        model=joblib.load(ROOT/'models/median.joblib') if name=='median' else CatBoostRegressor().load_model(str(ROOT/f'models/{name}.cbm'))
        pred=model.predict(features(df,name!='catboost_default'))
        report[name]={'MAE_USD':float(mean_absolute_error(df.price,pred)),
                      'RMSE_USD':float(np.sqrt(mean_squared_error(df.price,pred))),
                      'MAPE_percent':float(mean_absolute_percentage_error(df.price,pred)*100)}
        with mlflow.start_run(run_id=meta['run_ids'][name]):
            mlflow.log_metrics({'test_'+k:v for k,v in report[name].items()})
    result={'test_year':2010,'test_rows':len(df),'selected_on_validation':meta['selected'],'metrics':report}
    (ROOT/'results/metrics.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
