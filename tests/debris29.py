"""Release debris from multiple materials after filling the particle pool."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
canvas.draw();hide=True;running=False
for idx in (40,39):
 boxbench.select(idx);apply_design(False);canvas.draw()
 a=active.mesh
 params[0,1]=0;params[14,3]=MAX_GRIP
 for part,offset,section,tag in [('cone',168,10,5),('spider',216,13,12),('surround',792,10,2)]:
  inspect_part(section)
  i=a.parts[part][offset];params[15,3]=i
  for j in range(6):
   params[15,:3]=a.p[i]+np.array([-.002,0,.008])*(j+1)
   aa=active.run(24)
  params[15,3]=-1
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  flakes=x[(x[:,15]==-1)&(np.floor(x[:,14])==tag)]
  count=int.from_bytes(q.read_buffer(grid,30061*4,4),'little')
  assert len(flakes) and count>768
  # Inspect a freshly released fragment after it has left the original framing.
  pivot=flakes[np.argmax(flakes[:,2]),:3].copy()
  rig.lock='Fixed';yaw=.15;pitch=.1;dist=.012
  dirty=True;sample=0;canvas.draw()
  w,h=int(last[0,3]),int(last[1,3])
  film=np.frombuffer(q.read_buffer(frame,0,w*h*32),'f').reshape(-1,8)
  pixels=(film[:,3]==110).sum()
  print(idx,part,len(flakes),count,pixels,flush=True)
  # A fragment can be occluded by a fold. Inspect the opposite side too.
  if not pixels:
   yaw+=np.pi;pitch=-pitch;dirty=True;sample=0;canvas.draw()
   film=np.frombuffer(q.read_buffer(frame,0,w*h*32),'f').reshape(-1,8)
   pixels=(film[:,3]==110).sum()
   print('reverse',pixels,pivot,last[0,:3],flush=True)
  assert pixels
canvas.close()
