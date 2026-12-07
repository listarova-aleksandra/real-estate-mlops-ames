import os,json
from sqlalchemy import create_engine,text
from src.data import ROOT
engine=create_engine(os.environ['DATABASE_URL'].rsplit('/',1)[0]+'/airflow')
with engine.connect() as conn:
    rows=conn.execute(text("SELECT task_id,state FROM task_instance WHERE dag_id='ames_etl' AND run_id=(SELECT run_id FROM dag_run WHERE dag_id='ames_etl' ORDER BY execution_date DESC LIMIT 1) ORDER BY task_id")).fetchall()
result={r[0]:r[1] for r in rows}
assert result=={'clean_data':'success','load_raw':'success'},result
(ROOT/'results/airflow_tasks.json').write_text(json.dumps(result,indent=2))
print(result)
