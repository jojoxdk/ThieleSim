import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
canvas.draw()
def shot(name):
 for _ in range(3):pic=canvas.draw()
 Image.fromarray(np.asarray(pic)).save('../'+name+'.png')
 return np.asarray(pic).copy()
for index in [0,1]:
 load_preset(index);canvas.draw()
 inspect_part(19)
 assert (active.tri[:,3]==32).any()
 portTint=True;dirty=True
 cold=shot('port20cold'+str(index))
 params[0,:2]=active.b.tuning,6
 for j in range(24):
  aa=active.run(64)
  if aa[0,10]>4.:break
 assert np.isclose(abs(aa[0,5])/active.b.area,aa[0,10],rtol=.001)
 assert aa[0,10]>.05
 dirty=True
 fast=shot('port20fast'+str(index))
 before=bytes(q.read_buffer(state))
 portTint=False;dirty=True
 clear=shot('port20plain'+str(index))
 assert before==bytes(q.read_buffer(state))
 print(index,'speed m/s',aa[0,10],'changed',np.sum(np.any(clear!=fast,axis=2)),flush=True)
 assert (np.abs(clear.astype(float)-fast)>25).sum()>1000
canvas.close()
print('PASS')
