"""Turn up the front-panel drive in a single uninterrupted simulation."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
canvas.draw();canvas.draw()
speaker=active
assert active.b==boxbench.library[boxbench.HOME]
params[0,0]=400
params[44,0]=100
autoBatch=False;steps=96;mode=3
inspect_part(11)
def shot(tag):
 Image.fromarray(np.asarray(canvas.draw())).save('../'+tag+'18.png')
 assert running==False
def read(label):
 print(label,active.tick,'V',params[0,1],'heat sec',round(aa[71,2],3),'Cu C',round(aa[1,4],2),'former C',round(aa[1,5],2),'Re',round(aa[1,0],2),'peak mm',round(aa[334,5]*1000,3),'cut',aa[73,2],'open',aa[67,15],flush=True)
for voltage,frames in [(7,24),(12,24),(16,24),(22,48)]:
 params[0,1]=voltage
 running=True
 for j in range(frames):
  canvas.draw()
  assert active is speaker and params[44,2]==0 and params[10,3]==0 and params[9,0]==0 and abs(params[17,0])==0
  if aa[67,15]:break
 running=False;read('Level')
 if voltage==7:assert not aa[73,2];shot('lowdrive')
 if aa[67,15]:break
assert aa[67,15] and aa[6,12] in (1,2,4) and aa[73,2]>0 and aa[334,5]*1000<active.b.xmax
shot('conductor')
params[0,1]=0.;running=True
for j in range(24):canvas.draw()
running=False;read('Cool')
assert np.isfinite(aa).all() and aa[73,2]>0 and aa[6,12]!=3
print('PASS',aa[6,12:16])
canvas.close()
