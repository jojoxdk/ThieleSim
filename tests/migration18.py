from pathlib import Path
from tempfile import TemporaryDirectory
from assembly import load,save,Assembly
import sys,json
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('Designs')
seen=0
for file in root.glob('*.json'):
 before=file.read_bytes()
 b,hz,volts=load(file)
 with TemporaryDirectory() as folder:
  out=Path(folder)/file.name
  save(out,b,hz,volts)
  assert json.loads(out.read_bytes())['version']==4
  assert load(out)==(b,hz,volts)
  assert file.read_bytes()==before
  a=Assembly(b)
  print(file.name,b.name,a.count)
  seen+=1
print('PASS',seen)
