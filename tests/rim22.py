import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
canvas.draw()
def capture(name):
 global dirty
 dirty=True
 for _ in range(8):pix=canvas.draw()
 Image.fromarray(np.asarray(pix)).save('../'+name+'.png')
for idx in [40,39,0]:
 load_preset(idx);canvas.draw();hide=True
 a=active.mesh;r=active.b.outer*.0005
 assert all((active.tri[:,3]==t).any() for t in (33,34,35,36))
 inspect_part(10);yaw=1.08;pitch=.23;dist=3.96*r;pivot=np.array([0.,a.cy,-.08*r])
 capture('speaker22_'+str(idx))
 inspect_part(18);yaw=1.16;pitch=.15;dist=r*1.3;pivot=np.array([.91*r,a.cy,.025*r])
 capture('lip22_'+str(idx))
 hide=False
canvas.close()
print('PASS')
