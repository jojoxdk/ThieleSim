"""F4 configuration, save, reopen, draft, Apply and interact for non-library combinations."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from tempfile import TemporaryDirectory
from dataclasses import replace
with TemporaryDirectory() as folder:
 boxbench.folder=pathlib.Path(folder)
 for i,k in ((39,0),(39,1),(39,2),(4,3)):
  boxbench.select(i)
  d=boxbench.change_loading(boxbench.b,k)
  d=replace(d,V=7.,fs=43.,panel=3,wall=9.,braced=0,grain=1)
  path=boxbench.folder/'test.json'
  boxbench.assembly.save(path,d,45.,2.)
  boxbench.recall(path)
  assert boxbench.index==-1 and boxbench.b==d
  boxbench.opened=True;canvas.draw()
  wait_for_preview()
  assert draft.model.b==d and draft.model.tick>0
  apply_design();running=True;canvas.draw();running=False
  assert active.b==d and active.tick>0 and abs(aa[0,2])>0 and not aa[67,15]
  edit_active();assert boxbench.b==d and boxbench.index==-1
  old=active
  boxbench.b=replace(d,V=.08)
  apply_design()
  assert old is active and 'Cannot apply' in boxbench.message
  print(d.name,active.mesh.count,aa[0,2],'Pa',flush=True)
canvas.close()
print('PASS')
