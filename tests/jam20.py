from workmodel import *
from designs import library
import sys
def bench(ix,gain,side,tear,f=0.5,steps=2160):
 m=Model(library[ix]);a=m.mesh;m.attach(m.b.fs,gain);params[1,1]=side
 params[50,2:]=f,.72*f
 keys=[key for (i,j),key in a.damage.items() if {a.labels[i],a.labels[j]}=={'Spider','Former'}]
 if tear:
  assert m.cut_spider()==len(keys) and m.cut_spider()==0
 out=[]
 for _ in range(steps//48):
  v=m.run(48);out.append([v[334,8]*1000,v[334,10]*57.29578,v[2,12],v[3,6],v[3,7],v[334,4]*1000])
 x=np.array(out);t=x[len(x)//2:]
 assert np.isfinite(x).all()
 print(ix,gain,side,tear,f,'offset tilt normal slip stick mean',t[:,:5].mean(0).round(4),'pkpk mm',round(float(np.ptp(t[:,5])),5),'axial peak',round(float(v[334,5]*1000),4),'peak rub N',v[2,13],'cuts',v[73,2],'open',v[67,15],flush=True)
 return x,v
if __name__=='__main__':
 if not sys.argv[1:]:
  def compare(torn,mu):
   x,v=bench(40,.024,.4,torn,mu,2160)
   assert v[73,2]==144*int(torn) and not v[67,15]
   tail=x[len(x)//2:]
   return np.ptp(tail[:,5]),tail[:,4].mean(),v[2,13]
  full=compare(False,.5);stuck=compare(True,.5);slip=compare(True,0.)
  assert full[2]==0 and stuck[2]>0 and stuck[1]>0 and slip[1]==0
  assert stuck[0]<.5*min(full[0],slip[0])
  print('PASS')
 for arg in sys.argv[1:]:
  ix,gain,side,tear,f,steps=map(float,arg.split(','))
  bench(int(ix),gain,side,int(tear),f,int(steps))
