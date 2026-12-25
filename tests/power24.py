from workmodel import *
from designs import library,replace
m=Model(replace(library[41],feed=4));m.attach(5100.,130.);a=m.mesh
params[44,0]=50.
for j in range(16):
 v=m.run(96)
 print(j,v[335,8:12],v[73,2],flush=True)
 if v[335,11]:break
assert v[335,11] and not v[67,15]
coil=a.heads[-1][1]
flags=np.frombuffer(q.read_buffer(cuts),'u4')
assert any(flags[a.damage[tuple(sorted((i,coil[h-1])))]] for h,i in enumerate(coil))
assert v[335,8]==0 and v[335,10]>300 and v[335,3]==v[335,7]==0
m.live=True;m.attach(5100.,2.83)
for j in range(3):
 v=m.run(512)
 print(j,v[335,8:12],v[73,2],flush=True)
assert v[335,8]!=0 and np.isfinite(v).all()
print('PASS')
