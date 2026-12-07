import os,time
import requests
url=os.environ['MLFLOW_TRACKING_URI']+'/health'
for _ in range(90):
    try:
        if requests.get(url,timeout=2).status_code==200:
            print('MLflow is ready')
            break
    except requests.RequestException:
        pass
    time.sleep(1)
else:
    raise RuntimeError('MLflow startup timeout')
