"""Fire an isolated turn sample into actual moving triangles with all damage enabled."""
from workmodel import *
from designs import library
def check(index):
 m=Model(library[index]);a=m.mesh;m.attach(55,0);params[3,:3]=0
 for tag in [5,11 if m.b.xmax>=.28*m.b.outer else 2,4,12]:
  m.reset()
  faces=a.faces[a.faces[:,3]==tag,:3]
  f=faces[len(faces)//2+17]
  i=a.parts['winding'][551]
  mask=np.zeros(CUT_WORDS,'u4')
  for pair,flag in a.damage.items():
   if i in pair:mask[flag]=1
  q.write_buffer(cuts,0,mask)
  tri=a.p[f];axis=np.cross(tri[1]-tri[0],tri[2]-tri[0]);axis/=np.linalg.norm(axis)
  radius=a.wireRadius+(.006*m.b.outer*.0005 if tag in [2,11] else .00006)
  sample=m.initial[i].copy();sample[:3]=tri.mean(0)+axis*(radius+.00011);sample[4:7]=-axis*45.
  q.write_buffer(state,64*i,sample)
  m.run(1)
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  separation=np.dot(x[i,:3]-x[f,:3].mean(0),axis)
  reaction=np.dot(x[f,4:7].T@a.mass[f],axis)
  print(index,tag,'clearance um',separation*1.e6,'radius',radius*1.e6,'plate impulse',reaction,flush=True)
  assert separation>0 and reaction<0
if __name__=='__main__':
 for index in (0,39):check(index)
 print('PASS')
