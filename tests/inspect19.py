import sys
tag=sys.argv[1]
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
for index in [40,39]:
 load_preset(index);canvas.draw()
 for sec in [12,11,10]:
  inspect_part(sec);hide=True
  for vis in [0,1]:
   mode=vis;dirty=True
   for i in range(4):pix=canvas.draw()
   Image.fromarray(np.asarray(pix)).save('../'+tag+f'{index}_{sec}_{vis}.png')
 hide=False
canvas.close()
