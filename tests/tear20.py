# Reproduce a high grip pull near both glue lines and verify GPU skin spans.
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
import render as renderer
from PIL import Image
def inspect_skin(m):
 # Read back the live embedded GPU positions, not the rest topology.
 pos=np.frombuffer(q.read_buffer(renderer.skin),'f').reshape(-1,16)[:,:3]
 flags=np.frombuffer(q.read_buffer(cuts),'u4')
 f=m.tri[m.order[1:]]
 f=f[f[:,3]==14]
 def span(rows):
  v=pos[rows[:,:3]]
  return float(np.max(np.linalg.norm(v-np.roll(v,1,axis=1),axis=2)))*1000
 keep=(flags[f[:,4:7]]==0).all(1)
 index=f[:,7]-200001
 supports=m.masks[index,:3]
 old=(flags[supports[:,:2]]==0).all(1)&keep
 new=keep&(flags[supports]==0).all(1)&(flags[m.masks[index+1,:3]]==0).all(1)
 print('max visible mm, previous / current',span(f[old]),span(f[new]),'removed',sum(~new),flush=True)
 assert span(f[new])<active.b.outer*.16
 return span(f[old]),span(f[new])
canvas.draw()
results=[]
for idx in [40,39]:
 load_preset(idx);canvas.draw();hide=True
 for ring in [1,7]:
  repair_design();inspect_part(9)
  a=active.mesh
  i=a.parts['cone'][ring*48+24]
  params[14,3]=3775.;params[15,3]=i;params[0,1]=0
  for j in range(12):
   params[15,:3]=a.p[i]+[-.001*j,0,.008*(j+1)]
   aa=active.run(32)
  dirty=True;canvas.draw()
  print(idx,ring,'breaks',aa[73,2],flush=True)
  assert aa[73,2]>0
  results.append(inspect_skin(active))
  dirty=True;pix=canvas.draw()
  Image.fromarray(np.asarray(pix)).save('../tear20_%s_%s.png'%(idx,ring))
 hide=False
canvas.close()
assert max(x/y for x,y in results)>3
print('PASS')
