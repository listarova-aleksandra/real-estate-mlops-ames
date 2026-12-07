"""Equivalent of the reference's ingestion and cleaning DAGs for a new schema."""
import pendulum
from airflow import DAG
from airflow.operators.python import PythonOperator
from src.etl import ingest, clean
with DAG('ames_etl',start_date=pendulum.datetime(2024,1,1,tz='UTC'),
         schedule=None,catchup=False,tags=['lab9','Ames','ETL']) as dag:
    load_raw=PythonOperator(task_id='load_raw',python_callable=ingest)
    clean_data=PythonOperator(task_id='clean_data',python_callable=clean)
    load_raw >> clean_data
