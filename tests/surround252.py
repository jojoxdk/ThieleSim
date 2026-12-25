'''Reproduce the 55 Hz 1000 V failure and verify every surviving roll corner.'''
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
import render as renderer
from dataclasses import replace
canvas.draw()
def check(title,part='surround'):
 global dirty
 dirty=True;canvas.draw()
 for _ in range(3):pix=canvas.draw()
 Image.fromarray(np.asarray(pix)).save('../'+title+'.png')
 f=active.tri;mask=np.frombuffer(q.read_buffer(cuts),'u4')
 x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
 assert np.isfinite(x).all()
 ids=active.mesh.parts[part]
 faces=np.isin(f[:,3],[2,10,11])&np.isin(f[:,:3],ids).any(1)
 broken=np.flatnonzero(faces&np.any(mask[f[:,4:7]]&1,axis=1))
 count=int(np.frombuffer(q.read_buffer(renderer.studio.scrapArgs),'u4')[0])//180
 assert count>0 and len(broken)>0
 records=np.frombuffer(q.read_buffer(renderer.studio.order,65537*4,count*48),'u4').reshape(-1,12)
 records=records[np.isin(records[:,0]&65535,broken)]
 tokens=np.sort(records[:,0])
 exp=np.concatenate([broken[x[f[broken,i],10]<.999]|((i+1)<<16) for i in range(3)])
 assert np.array_equal(tokens,np.sort(exp))
 assert np.isfinite(records[:,1:10].view('f')).all()
 owners=records[:,11]
 lengths=np.linalg.norm(records[:,7:10].view('f'),axis=1)
 skin=np.isin(owners,ids)
 assert np.all(lengths[skin]>0)
 print(title,len(broken),'of',faces.sum(),'faces,',len(records),'retained corners, median depth mm',np.median(lengths[skin])*1000,flush=True)
 return len(broken)/faces.sum()
for index,rubber in [(40,0),(40,1),(39,0)]:
 boxbench.select(index);boxbench.b=replace(boxbench.b,roll=rubber);apply_design(False)
 hide=True;frame_design(True)
 assert active.b.roll==rubber
 if index==40 and '--pull' not in sys.argv:
  params[0,:2]=55,1000
  for _ in range(51):aa=active.run(96)
  assert check('blast252_'+str(rubber))<.5
  assert not np.any(np.frombuffer(q.read_buffer(cuts),'u4')[active.rollPairs[active.mesh.parts['surround'],1]])
  repair_design()
 part='PR surround' if index==39 else 'surround'
 ids=active.mesh.parts[part];i=ids[8*96+12]
 params[0,1]=0.;params[14,3]=MAX_GRIP;params[15,3]=i
 for j in range(12):
  params[15,:3]=active.mesh.p[i]+np.array([0.,.0005,.005])*(j+1)
  aa=active.run(8)
 params[15,3]=-1
 yaw=.24;pitch=.2;dist=.075;pivot=active.mesh.p[i].copy();pivot[2]+=.006
 assert check('grip252_%s_%s'%(index,rubber),part)<.65
 repair_design();dirty=True;canvas.draw()
 assert np.frombuffer(q.read_buffer(renderer.studio.scrapArgs),'u4')[0]==0
 hide=False
canvas.close()
print('PASS')
