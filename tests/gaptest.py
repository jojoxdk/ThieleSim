"""Compare two identical sideways impulses with intact and severed spider."""
from workmodel import *
from designs import library
m=Model(library[0]);m.attach(55,0)
a=m.mesh;params[3,:3]=0
def trial(cut,vel):
 m.reset()
 if cut:
  assert m.cut_spider()==144
 y=m.initial.copy()
 for part in ['winding','former','cap','cone']:y[a.parts[part],4]=vel
 q.write_buffer(state,0,y)
 shifts=[]
 for j in range(12):
  v=m.run(24)
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  shifts.append(1000*((x[a.parts['winding'],0]-a.p[a.parts['winding'],0]).mean()-(x[a.parts['motor'],0]-a.p[a.parts['motor'],0]).mean()))
 print(cut,vel,np.round(shifts,3),v[2,12:],v[73,2],flush=True)
 return max(shifts),v[2,13]
trial(False,0)
for vel in [.15,.32,.6]:
 full=trial(False,vel);free=trial(True,vel)

