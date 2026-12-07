import subprocess
from src.data import ROOT

def run(*args):subprocess.run(args,check=True,cwd=ROOT)
if not (ROOT/'.dvc').exists():run('dvc','init')
run('dvc','remote','add','-f','-d','minio','s3://lab9-dvc/cache')
run('dvc','remote','modify','minio','endpointurl','http://minio:9000')
run('dvc','add','data/raw/AmesHousing.tsv')
