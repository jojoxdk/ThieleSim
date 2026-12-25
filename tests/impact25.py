import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from engine import grid
from strike25 import strike
canvas.draw()
for index in (40,39,41,0):
 load_preset(index);canvas.draw()
 for speed in (20,40,65,90,125):
  repair_design()
  params[0,1]=0.
  ids=strike(active.mesh,speed)
  aa=active.run(112)
  count,events=np.frombuffer(q.read_buffer(grid,30061*4,8),'u4')
  print(index,speed,'m/s',count,'chips',events,'hits',flush=True)
canvas.close()