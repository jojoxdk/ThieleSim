# Controlled tracer advection. Use the workbench geometry, solver channel
# and GPU projection, with known inlet flow or diaphragm velocity.
from workmodel import *
from designs import library
f=rt.fumes
for ix in (0,1,2,40):
 m=Model(library[ix]);m.attach(55,0);a=m.mesh
 origin=np.frombuffer(q.read_buffer(stats,1326*16,16),'f').copy()
 h=origin[3];center=np.array([0,a.cy,0])
 if m.b.area:center[1]=a.p[a.parts['duct'][:48],1].mean()
 z,y,x=np.indices((48,72,56),dtype='f')
 dx,dy,dz=[(v+.5)*h+o-c for v,o,c in zip((x,y,z),origin,center)]
 radius=np.sqrt(dx**2+dy**2)
 mask=(radius<max(h*1.7,m.b.w*.00024))&(abs(dz)<h*1.3) if m.b.area else (radius<a.b.outer*.00025)&(dz>0)&(dz<h*4)
 result=[]
 for sign in (-1,0,1):
  m.reset();v=m.meters();v[2,7]=180;v[0,5]=sign*m.b.area*.45
  pose=m.initial.copy()
  if not m.b.area:
   for name in ('cone','cap','surround'):pose[a.parts[name],6]=sign*.45
  q.write_buffer(state,0,pose)
  data=np.zeros((48,72,56,8),'f')
  data[...,4]=np.exp(-((dz/h-1)**2+(radius/h)**2*.25)*.35)*30
  q.write_buffer(f.air,0,data);f.time=0.;f.tick=0.
  for step in range(1,5):
   v[0,15]=step*96;v[71,2]=.002*step
   enc=dev.create_command_encoder();f.step(enc,v);q.submit([enc.finish()])
  out=np.frombuffer(q.read_buffer(f.air),'f').reshape(data.shape)
  assert np.isfinite(out).all()
  result.append([out[...,2][mask].mean(),(dz*out[...,4]).sum()/out[...,4].sum()])
 print(ix,'velocity m/s and centroid m',result,flush=True)
 assert result[0][0]<-.005 and result[2][0]>.005 and abs(result[1][0])<1.e-6
 assert result[2][1]>result[0][1]
