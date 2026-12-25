"""Real basket fracture followed by controlled impacts of the recovered chips."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from engine import grid
from PIL import Image
canvas.draw()
def readback():
 return np.frombuffer(q.read_buffer(state),'f').reshape(-1,16).copy()
def events():return int(np.frombuffer(q.read_buffer(grid,30062*4,4),'u4')[0])
def inject(pair,gap,speed,miss=0.,hot=False):
 global aa
 repair_design()
 params[3,:3]=0.;params[0,1]=0
 origin=np.array([0,.025,.065])
 pair=pair.copy()
 pair[:,:3]=origin
 pair[:,0]+=[-gap*.5,gap*.5];pair[0,1]+=miss
 pair[:,4:7]=0;pair[:,4]=[speed,-speed]
 if hot:pair[:,8]=1130
 q.write_buffer(state,16382*64,pair)
 q.write_buffer(grid,30061*4,np.array([2],'u4'))
 assert events()==0
 aa=active.run(1)
 y=readback()
 assert np.isfinite(y).all()
 print('speed',2*speed,'m/s','offset',miss,'normal response',y[-2:,4],'impacts',events(),'sparks',sum(y[:,15]==-3),flush=True)
 return y
for idx in [40,39]:
 load_preset(idx);canvas.draw();hide=True
 inspect_part(18);a=active.mesh;i=a.parts['basket'][96+9]
 params[3,:3]=0;params[0,1]=0;params[15,3]=i;params[14,3]=45000.
 for j in range(8):
  params[15,:3]=a.p[i]+np.array([0,1,0])*.065*active.b.outer*.001*(j+1)/8
  aa=active.run(12)
 params[15,3]=-1;aa=active.run(240)
 x=readback()
 chips=x[x[:,15]==-2]
 print('design',idx,len(chips),'recovered chips, natural events',events(),flush=True)
 assert len(chips)>=2
 pair=chips[np.argsort(chips[:,13])[-2:]]
 r=.72*pair[:,13].sum()
 y=inject(pair,r,0.,hot=True);assert events()==0
 y=inject(pair,r,.5);assert events()==0 and y[-2,4]<.5
 y=inject(pair,r+.0001,18,miss=1.1*r);assert events()==0
 y=inject(pair,r,-18);assert events()==0
 y=inject(pair,r+.0001,18);assert events()==1 and (y[:,15]==-3).sum()==4
 assert y[-2,4]-y[-1,4]<-10.
 masses=pair[:,13]**2
 assert abs(np.average(y[-2:,4]-[18,-18],weights=masses))<.02
 inspect_part(10);yaw=.29;pitch=.2;dist=.021;pivot=np.array([0.,.025,.065])
 aa=active.run(23);dirty=True
 pix=canvas.draw()
 z=readback()
 assert events()==1 and (z[z[:,15]==-3,8]<y[y[:,15]==-3,8]).all()
 assert (z[:,15]==-3).sum()==4
 Image.fromarray(np.asarray(pix)).save('../sparks25_'+str(idx)+'.png')
 w,h=int(last[0,3]),int(last[1,3])
 film=np.frombuffer(q.read_buffer(frame,0,w*h*32),'f').reshape(-1,8)
 print('luminous pixels',sum((film[:,3]==111)&(film[:,0]>1.)),flush=True)
 assert np.any((film[:,3]==111)&(film[:,0]>1.))
 aa=active.run(2400);assert not np.any(readback()[:,15]==-3)
 hide=False
canvas.close()
print('PASS')
