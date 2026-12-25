"""Exercise real moving coordinates, GPU picking, world cuts, and the panel gauge."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
def draw_test(name=''):
 global dirty
 dirty=True;canvas.draw()
 pix=canvas.draw()
 if name:Image.fromarray(np.asarray(pix)).save('../'+name+'.png')
 return last.copy()
def film():
 w,h=last[:2,3].astype(int)
 return np.frombuffer(q.read_buffer(frame,0,int(w*h)*32),'f').reshape(h,w,8)
def state_bytes():return bytes(q.read_buffer(state))
canvas.draw()
load_preset(40);draw_test()
a=active.mesh
params[3,:3]=0.;params[0,1]=0.
inspect_part(8)
before=draw_test()
angle=.23;c=np.cos(angle);s0=np.sin(angle)
rot=np.array([[c,-s0,0],[s0,c,0],[0,0,1]])
shift=np.array([.024,.114,.02])
vel=np.array([2.,.84,-.1])
m=active.initial.copy()
m[:a.count,:3]=a.p@rot.T+shift
m[:a.count,4:7]=vel
q.write_buffer(state,0,m)
aa=active.run(48)
after=draw_test()
center=rig.tracker.rest[rig.tracker.targets['Box']].mean(0)
eye=before[0,:3]+rot@center-center+shift+.001*vel
error=np.linalg.norm(eye-after[0,:3])
print('Box transformed eye error m',error,'rigid residual mm',viewui.panel_data(a,29,rig.tracker)[2].max(),flush=True)
assert error<.00012 and np.array_equal(before[1:4,:3],after[1:4,:3])
rig.lock='Box'
full=draw_test()
assert np.allclose(full[1:4,:3],before[1:4,:3]@rot.T,atol=.001)
rig.lock='Auto'
assert np.array_equal(draw_test(),after)
raw=state_bytes()
for lock in ('Fixed','Shift','Coil','Motor','Driver','Box','Auto'):
 rig.change(section,lock)
 assert np.allclose(draw_test()[:4,:3],after[:4,:3],atol=.000001)
assert raw==state_bytes()
rig.tracker.reset();rig.tracker.recorded(raw)
assert np.allclose(draw_test()[:4,:3],after[:4,:3],atol=.000001)
launch('Spin');running=False
assert section==20
aa=active.run(350)
inspect_part(22)
draw_test('half25')
plane=rig.uniforms(22,a)[0]
rim=grabber.positions()[a.parts['rim'][:48]]
print('spin',plane,'rim center offset m',plane[:3]@rim.mean(0)+plane[3],flush=True)
assert abs(plane[:3]@rim.mean(0)+plane[3])<.0001 and abs(plane[2])>.05
assert last[3,3]<0
h,w=film().shape[:2]
def check_half():
 data=film()
 ys,xs=np.nonzero((data[:,:,3].astype(int)%128)<80)
 assert len(xs)>10000
 pos=np.array([pixel_ray(last,x+.5,y+.5,w,h)[0]+last[3,:3]*data[y,x,7] for x,y in zip(xs[::61],ys[::61])])
 plane=rig.uniforms(22,a)[0]
 d=pos@plane[:3]+plane[3]
 print('visible points',len(xs),'cut distance',d.min(),d.max(),flush=True)
 assert d.max()<.00018 and d.min()<-.005
 for y,x in zip(ys[::503],xs[::503]):
  j=pick(x,y,w,h)
  if j>=0:
   ids,pts,xy=grabber.select(x,y,50,last,w,h)
   if len(ids)>2 and j in ids:break
 else:raise AssertionError('no matching visible brush')
 assert np.max(np.linalg.norm(xy-[x,y],axis=1))<=50
 point=pts[0]
 projected=grabber.project(np.array([point,point+.15*last[3,:3]]),last,w,h)
 assert np.linalg.norm(projected[0]-projected[1])<.005
check_half()
rig.side=-1;rig.cut=.19;draw_test();check_half()
io=im.get_io()
for down in (True,False):io.add_key_event(im.Key.o,down);canvas.draw()
canvas.draw()
assert last[3,3]>0
repair_design();inspect_part(29);draw_test()
ids,_,mm,_=viewui.panel_data(a,29,rig.tracker)
assert mm.max()<1e-4
i=ids[np.argmin(np.linalg.norm(a.p[ids,:2],axis=1))]
params[13,1]=1300.
aa=active.run(240)
params[13,1]=0
ids,delta,mm,peak=viewui.panel_data(a,29,rig.tracker)
print('back panel peak mm',mm[peak],flush=True)
assert .0001<mm[peak]<1
rig.limit=float(mm.max())
draw_test('flex25')
assert last[3,3]<0
canvas.close()
print('PASS')
