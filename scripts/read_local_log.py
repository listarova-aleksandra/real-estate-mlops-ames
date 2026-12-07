"""Show a local diagnostic tail with .env values redacted."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
text=Path(sys.argv[1]).read_text(errors='replace')
for line in (root/'.env').read_text().splitlines():
    if '=' in line:
        value=line.split('=',1)[1]
        if value:text=text.replace(value,'[REDACTED]')
print('\n'.join(text.splitlines()[-int(sys.argv[2] if len(sys.argv)>2 else 20):]))
