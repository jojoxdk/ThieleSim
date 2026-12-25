import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
canvas.draw();canvas.draw()
for i,b in enumerate(boxbench.library):
 if not b.combo:continue
 load_preset(i)
 assert active.b==b,boxbench.message
 canvas.draw()
 if b.combo.name in ('Vox AC15C1','Orange Rocker 15'):
  Image.fromarray(np.asarray(canvas.draw())).save('../'+b.combo.name.split()[0]+'.png')
 params[0,1]=20
 v=active.run(96)
 limit=math.sqrt(2*b.combo.watts*b.combo.ohms)
 assert 0<abs(v[0,0])<=limit and v[0,1]!=0 and not v[73,2],(b.name,v[0],v[73])
 voltage=v[0,0]
 active.reset();active.bypass=True
 v=active.run(96)
 assert abs(voltage-v[0,0])>.01
 print(i,b.name,voltage,'direct',v[0,0],flush=True)
canvas.close()
