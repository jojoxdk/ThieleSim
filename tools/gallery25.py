"""Offscreen rendering of each actual inspection mode, including projection changes."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
canvas.draw()
for index in list(map(int,[s for s in sys.argv[1:] if s.isdigit()])) or [40]:
 load_preset(index)
 boxbench.opened=False
 canvas.draw()
 hide='--hide' in sys.argv
 keys=[v.key for v in views.catalog if active.b.area or v.key!=19]
 gallery=Image.new('RGB',(4*410,math.ceil(len(keys)/4)*231))
 for j,key in enumerate(keys):
  inspect_part(key)
  canvas.draw()
  pix=Image.fromarray(np.asarray(canvas.draw()))
  assert last is not None and int(last[4,1])==key and sample>0,(key,sample)
  if '--full' in sys.argv:pix.save(f'../view{index}_{key}.png')
  if not hide:pix=pix.crop((254,180,1310,806))
  gallery.paste(pix.resize((410,231),Image.Resampling.LANCZOS),(410*(j%4),231*(j//4)))
  print(index,key,views.by_key[key].title,flush=True)
 gallery.save(f'../gallery{index}.png')
canvas.close()