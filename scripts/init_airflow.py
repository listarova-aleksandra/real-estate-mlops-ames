import json,os,subprocess
subprocess.run(['airflow','db','migrate'],check=True)
result=subprocess.run(['airflow','users','list','--output','json'],check=True,capture_output=True,text=True)
# CLI warnings may precede JSON. A fresh project normally has no users.
try:
    users=json.loads(result.stdout[result.stdout.index('['):])
except (ValueError,json.JSONDecodeError):
    users=[]
if not any(u.get('username')=='student' for u in users):
    subprocess.run(['airflow','users','create','--username','student',
        '--password',os.environ['ADMIN_PASSWORD'],'--firstname','Lab','--lastname','Student',
        '--role','Admin','--email','student@example.invalid'],check=True)
