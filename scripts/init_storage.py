import time
import boto3
import os
from botocore.exceptions import BotoCoreError, ClientError
s3=boto3.client('s3', endpoint_url=os.environ['MLFLOW_S3_ENDPOINT_URL'])
for attempt in range(60):
    try:
        names={b['Name'] for b in s3.list_buckets()['Buckets']}
        for name in ['lab9-artifacts', 'lab9-dvc']:
            if name not in names: s3.create_bucket(Bucket=name)
        print('S3 buckets ready: lab9-artifacts, lab9-dvc')
        break
    except (BotoCoreError, ClientError):
        if attempt==59: raise
        time.sleep(2)
