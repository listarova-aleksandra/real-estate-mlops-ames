"""Download the original public file and verify a pinned SHA-256."""
from pathlib import Path
import hashlib
import json
from urllib.request import urlopen
from src.data import ROOT
URL='https://jse.amstat.org/v19n3/decock/AmesHousing.txt'
SHA256='6cfe6cb525ba437de428653a1040e2aed7d696640bf75203786a6d7a0e67cfcc'

def download():
    path=ROOT/'data/raw/AmesHousing.tsv'
    path.parent.mkdir(parents=True,exist_ok=True)
    blob=path.read_bytes() if path.exists() else urlopen(URL,timeout=60).read()
    actual=hashlib.sha256(blob).hexdigest()
    if actual!=SHA256: raise ValueError(f'Source checksum mismatch: {actual}')
    if not path.exists(): path.write_bytes(blob)
    (ROOT/'results').mkdir(exist_ok=True)
    (ROOT/'results/download.json').write_text(json.dumps({'url':URL,'sha256':actual,'bytes':len(blob)},indent=2))
    print(f'Validated AmesHousing.tsv: {len(blob)} bytes, SHA-256 {actual}')
    return str(path)
if __name__=='__main__': download()
