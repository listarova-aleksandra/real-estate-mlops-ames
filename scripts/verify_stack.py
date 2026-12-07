"""Verify database, experiment registry and actual S3 objects after the run."""
import os,json
import boto3
import mlflow
from sqlalchemy import create_engine,text
from src.data import ROOT
engine=create_engine(os.environ['DATABASE_URL'])
with engine.connect() as conn:
    rows=conn.execute(text('SELECT count(*) FROM housing.houses_clean')).scalar()
engine.dispose()
client=mlflow.MlflowClient()
experiment=client.get_experiment_by_name('lab9_ames')
runs=client.search_runs([experiment.experiment_id])
version=client.get_model_version_by_alias('AmesHousePrice','champion')
s3=boto3.client('s3',endpoint_url=os.environ['MLFLOW_S3_ENDPOINT_URL'])
counts={}
for bucket in ['lab9-artifacts','lab9-dvc']:
    counts[bucket]=sum(len(p.get('Contents',[])) for p in s3.get_paginator('list_objects_v2').paginate(Bucket=bucket))
assert rows==2930 and len(runs)>=9 and all(counts.values())
result={'postgres_rows':rows,'mlflow_runs':len(runs),'registered_model':'AmesHousePrice',
        'champion_version':version.version,'s3_objects':counts}
(ROOT/'results/stack_check.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
