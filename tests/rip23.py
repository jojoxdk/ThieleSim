"""Pull an actual node free. Check all missing paper faces in the draw list."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
import render as renderer
from PIL import Image
canvas.draw()
def snapshot():
 global dirty
 dirty=True
 image=canvas.draw()
 a=active.mesh
 count,instances,start,base,particles,copies,first,offset=np.frombuffer(q.read_buffer(renderer.studio.scrapArgs),'u4')
 assert copies==1 and particles%36==0 and first==67108864 and offset==0
 assert instances==1 and start==1048576 and count%180==0
 flags=np.frombuffer(q.read_buffer(cuts),'u4')
 faces=active.tri
 expected=(np.isin(faces[:,3],[2,10,11,12,4,5,6,30,18,33,34,35,36])&(faces[:,7]<200000)&(faces[:,:3].max(axis=1)<16384)&np.any(flags[faces[:,4:7]]%2==1,axis=1))
 rows=np.flatnonzero(expected)
 assert len(rows)>0 and count==540*len(rows),(count,len(rows))
 records=np.frombuffer(q.read_buffer(renderer.studio.order,65537*4,int(count//180)*48),'u4').reshape(-1,12)
 assert np.array_equal(np.sort(records[:,0]&65535),np.repeat(rows,3))
 assert np.array_equal(records[:,11],faces[records[:,0]&65535,(records[:,0]>>16)-1])
 x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
 assert np.isfinite(x).all()
 dots=x[x[:,15]==-1]
 print('faces',len(rows),'cells',len(records),'flecks',len(dots),'cuts',sum(flags[:len(a.damage)+1]!=0),flush=True)
 return image,records,x,dots
for idx in [40,39]:
 boxbench.select(idx);apply_design(persist=False);canvas.draw();hide=True
 inspect_part(10);a=active.mesh;r=active.b.outer*.0005
 i=a.parts['cone'][3*48+24]
 yaw=.30;pitch=.15;dist=1.32*r;pivot=a.p[i].copy();pivot[2]+=.25*r
 params[0,1]=0;params[14,3]=MAX_GRIP;params[15,3]=i
 for j in range(6):
  params[15,:3]=a.p[i]+np.array([-.002,0,.008])*(j+1)
  aa=active.run(24)
 params[15,3]=-1
 pix,cells,x,flakes=snapshot()
 assert len(flakes)>0 and np.any(cells[:,11]==i)
 print('pull displacement',np.linalg.norm(x[i,:3]-a.p[i]),'m, flake radius',flakes[:,13].min(),flakes[:,13].max(),flush=True)
 Image.fromarray(np.asarray(pix)).save('../rip25_'+str(idx)+'.png')
 aa=active.run(96)
 _,_,y,more=snapshot()
 assert len(more)>=len(flakes) and np.linalg.norm(more[-1,:3]-flakes[-1,:3])>1e-6
 repair_design();dirty=True;canvas.draw()
 assert np.frombuffer(q.read_buffer(renderer.studio.scrapArgs),'u4')[0]==0
 assert not np.any(np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:,15]==-1)
 # Remove the cone from view and pull a channel beyond its ductility.
 inspect_part(18);i=a.parts['basket'][96+9];params[3,:3]=0;params[0,1]=0
 params[15,3]=i;params[14,3]=45000.
 for j in range(8):
  params[15,:3]=a.p[i]+np.array([0,1,0])*.088*active.b.outer*.001*(j+1)/8
  aa=active.run(12)
 params[15,3]=-1;aa=active.run(240)
 pix,cells,x,flakes=snapshot()
 assert not len(flakes) and (x[:,15]==-2).any()
 Image.fromarray(np.asarray(pix)).save('../spoke25_'+str(idx)+'.png')
 hide=False
canvas.close()
print('PASS')
