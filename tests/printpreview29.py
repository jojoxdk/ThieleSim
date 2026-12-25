"""Switch prints during construction, then apply the latest draft and drive it."""
import sys,time
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
canvas.draw()
edit_active()
canvas.draw()
for i in (128,124,131,132):
 boxbench.select(i);canvas.draw()
 assert draft.job is not None
boxbench.applyNow=True
frames=0
start=time.monotonic()
while boxbench.opened and time.monotonic()-start<30:
 canvas.draw();frames+=1
 assert not boxbench.buildError,boxbench.buildError
print('frames during build',frames,'seconds',time.monotonic()-start,flush=True)
assert frames>1 and not boxbench.opened and active.b==boxbench.library[132]
a=active.mesh
print(a.printReport)
for (ids,_),part in zip(a.printAxes,a.printReport):
 if 'Grille' in part['name']:
  # Euler characteristic of the closed perforated cover.
  assert 1+part['faces']//4-len(ids)//2>=270
assert active.run(96)[0,2]!=0
canvas.close()
