"""Compare median, reference-like CatBoost and tuned CatBoost. No test access."""
import json
import joblib
import pandas as pd
import yaml
import optuna
import mlflow
from catboost import CatBoostRegressor
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_absolute_error
from mlflow.models import infer_signature
from src.data import ROOT, features, CATEGORICAL

def main():
    cfg=yaml.safe_load((ROOT/'params.yaml').read_text())['model']
    train=pd.read_parquet(ROOT/'data/processed/train.parquet')
    valid=pd.read_parquet(ROOT/'data/processed/validation.parquet')
    mlflow.set_experiment('lab9_ames')
    (ROOT/'models').mkdir(exist_ok=True)
    common=dict(iterations=cfg['iterations'],random_seed=cfg['seed'],
                thread_count=cfg['thread_count'],verbose=False,allow_writing_files=False,
                loss_function='RMSE',cat_features=CATEGORICAL)
    runs={}; scores={}; models={}
    median=DummyRegressor(strategy='median').fit(features(train),train.price)
    with mlflow.start_run(run_name='median') as run:
        score=mean_absolute_error(valid.price,median.predict(features(valid)))
        mlflow.log_param('strategy','median');mlflow.log_metric('validation_MAE_USD',score)
        mlflow.sklearn.log_model(median,'model',input_example=features(train).head(2),
                                signature=infer_signature(features(train),median.predict(features(train))))
        runs['median']=run.info.run_id;scores['median']=float(score)
    models['median']=median
    default=CatBoostRegressor(**common,depth=6,learning_rate=.05)
    default.fit(features(train,False),train.price)
    with mlflow.start_run(run_name='catboost_default') as run:
        score=mean_absolute_error(valid.price,default.predict(features(valid,False)))
        mlflow.log_params(dict(depth=6,learning_rate=.05,iterations=cfg['iterations'],engineered=False))
        mlflow.log_metric('validation_MAE_USD',score)
        mlflow.catboost.log_model(default,'model',input_example=features(train,False).head(2))
        runs['catboost_default']=run.info.run_id;scores['catboost_default']=float(score)
    models['catboost_default']=default
    with mlflow.start_run(run_name='catboost_optuna') as parent:
        def objective(trial):
            params=dict(depth=trial.suggest_int('depth',4,7),
                learning_rate=trial.suggest_float('learning_rate',.02,.12,log=True),
                l2_leaf_reg=trial.suggest_float('l2_leaf_reg',1.,10.,log=True))
            model=CatBoostRegressor(**common,**params)
            model.fit(features(train),train.price)
            mae=float(mean_absolute_error(valid.price,model.predict(features(valid))))
            with mlflow.start_run(run_name=f'trial_{trial.number}',nested=True):
                mlflow.log_params(params);mlflow.log_metric('validation_MAE_USD',mae)
            return mae
        study=optuna.create_study(direction='minimize',sampler=optuna.samplers.TPESampler(seed=cfg['seed']))
        study.optimize(objective,n_trials=cfg['trials'])
        tuned=CatBoostRegressor(**common,**study.best_params)
        tuned.fit(features(train),train.price)
        models['catboost_tuned']=tuned
        scores['catboost_tuned']=float(study.best_value);runs['catboost_tuned']=parent.info.run_id
        mlflow.log_params({**study.best_params,'iterations':cfg['iterations'],'engineered':True,'trials':cfg['trials']})
        mlflow.log_metric('validation_MAE_USD',study.best_value)
        mlflow.catboost.log_model(tuned,'model',input_example=features(train).head(2))
        study.trials_dataframe().to_csv(ROOT/'results/optuna_trials.csv',index=False)
        mlflow.log_artifact(str(ROOT/'results/optuna_trials.csv'))
    # Choose with validation only; keep honest if tuning does not improve the default.
    chosen=min(['catboost_default','catboost_tuned'],key=scores.get)
    for name,model in models.items():
        if name!='median':model.save_model(str(ROOT/f'models/{name}.cbm'))
    joblib.dump(median,ROOT/'models/median.joblib')
    version=mlflow.register_model(f'runs:/{runs[chosen]}/model','AmesHousePrice')
    mlflow.MlflowClient().set_registered_model_alias('AmesHousePrice','champion',version.version)
    metadata={'selected':chosen,'engineered':chosen=='catboost_tuned','run_ids':runs,
              'validation_MAE_USD':scores,'registered_version':version.version,
              'known_ids':train.property_id.astype(int).tolist(),
              'categories':{c:sorted(features(train)[c].unique().tolist()) for c in CATEGORICAL},
              'train_years':[2006,2007,2008],'currency':'USD'}
    (ROOT/'models/metadata.json').write_text(json.dumps(metadata,indent=2))
    (ROOT/'results/training.json').write_text(json.dumps({k:v for k,v in metadata.items() if k not in ['known_ids','categories']},indent=2))
    sample=train.iloc[0].to_dict()
    from src.data import BASE
    example={k:(int(sample[k]) if k in ['property_id','year_built','overall_quality','overall_condition','bedrooms','rooms','full_bath','half_bath'] else sample[k]) for k in ['property_id']+BASE}
    (ROOT/'results/example.json').write_text(json.dumps(example,indent=2))
    print(json.dumps({'selected':chosen,'validation_MAE_USD':scores,'registry_version':version.version},indent=2))
if __name__=='__main__':main()
