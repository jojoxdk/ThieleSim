"""Unbraked sine overload, normalized by estimated cold winding power per moving mass.
This is a stress survey. There is no pass condition requiring an electrical open.
"""
from workmodel import *
from designs import library,solve
from collections import Counter
import sys
ramp='--ramp' in sys.argv
for index in [int(x) for x in sys.argv[1:] if x!='--ramp'] or range(len(library)):
 b=library[index]
 m=Model(b)
 hz=400
 z=solve(b,hz,1.)[1]
 volts=min(1000.,z*math.sqrt(12000.*m.mesh.mms/b.re))
 m.attach(hz,volts)
 params[44,0]=100.
 if ramp:
  # Raise the same source voltage over ten cycles. No mechanical restraints.
  for block in range(40):
   params[0,1]=volts*(block+1)/40
   a=m.run(30)
  print('RAMP',index,'after 25 ms',a[334,5]*1e3,'mm','cuts',a[73,2],flush=True)
 for j in range(18):
  a=m.run(240)
  assert np.isfinite(a).all()
  if a[67,15] or a[73,2]>200:break
 for k in range(2):a=m.run(240)
 mesh=m.mesh
 flags=np.frombuffer(q.read_buffer(cuts),'u4')
 lost=Counter((mesh.labels[i],mesh.labels[k],mesh.pairs[i,k][3]) for (i,k),key in mesh.damage.items() if flags[key])
 print('HEAT',index,'V',round(float(volts),2),'sec',round(a[71,2],2),'peak_C',round(a[6,9],2),'xmm',round(a[334,5]*1000,3),'Xmax',b.xmax,'open',int(a[67,15]),'reason',int(a[6,12]),'loose',int(a[67,7]),'cuts',int(a[73,2]),'burn',int(a[73,7]),lost.most_common(3),flush=True)
