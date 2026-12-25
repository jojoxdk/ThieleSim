import sys
tag=sys.argv[1]
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
for index in [40,39]:
 load_preset(index);canvas.draw()
 for sec in [10,16]:
  inspect_part(sec);hide=True
  if sec==10:
   yaw=2.32;pitch=.33;dist=active.b.outer*.00264;pivot[2]=-.00032*active.b.outer*(2 if index==39 else 1)
  for vis in [0]:
   mode=vis;dirty=True
   for i in range(4):pix=canvas.draw()
   Image.fromarray(np.asarray(pix)).save('../'+tag+f'{index}_{sec}_{vis}.png')
 hide=False
canvas.close()
