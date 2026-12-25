"""Compare actual panel shader output at identical material samples after a rigid turn."""
import sys,engine
sys.argv.append('--test')
source_fn=engine.source
def diagnostic(name):
 code=source_fn(name)
 if name=='studio.wgsl':
  # Bypass studio lights only. Capture finish color and perturbed normals.
  code=code.replace('let visibility=directShadow(p,n,angle);','if(mat==0u){frontNormal=matl.normal;return matl.base;}\n let visibility=directShadow(p,n,angle);')
 return code
engine.source=diagnostic
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
canvas.draw()
load_preset(40);canvas.draw()
hide=True;reconstruction=False;inspect_part(15)
rig.lock='Box'
def sample_surface(r):
 global dirty
 a=active.mesh
 x=active.initial.copy()
 x[:a.count,:3]=a.p@r.T+[.041,.40,-.016]
 q.write_buffer(state,0,x)
 rig.tracker.update(x[rig.tracker.ids,:3])
 dirty=True;canvas.draw()
 w,h=last[:2,3].astype(int)
 f=np.frombuffer(q.read_buffer(frame,0,int(w*h)*32),'f').reshape(-1,8)
 assert np.isfinite(f).all()
 return f
errors=[]
for veneer in (0,1,2):
 ref=sample_surface(np.eye(3))
 for angle in (44,54,90,143):
  a=math.radians(angle);c=math.cos(a);sn=math.sin(a)
  r=np.array([[c,0,sn],[0,1,0],[-sn,0,c]])
  cur=sample_surface(r)
  mask=(ref[:,3]%128==0)&(ref[:,3]==cur[:,3])&(ref[:,7]>0)
  assert mask.sum()>100000
  albedo=np.abs(cur[mask,:3]-ref[mask,:3]).mean()
  normal=np.abs(cur[mask,4:7]-ref[mask,4:7]@r.T).mean()
  print(veneer,angle,mask.sum(),albedo,normal,flush=True)
  errors.append(max(albedo,normal))
canvas.close()
assert max(errors)<.001
print('PASS')
