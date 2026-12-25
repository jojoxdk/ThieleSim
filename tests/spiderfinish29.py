"""Contact heat in the spider must not turn fabric into molten copper."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
load_preset(40)
hide=True
running=False
inspect_part(32)
yaw=2.76
pitch=.14
dist*=.87
ids=active.mesh.parts['spider']
def frame_with(surface_heat):
 global dirty,sample
 nodes=active.initial.copy()
 nodes[ids,11]=surface_heat
 q.write_buffer(state,0,nodes)
 dirty=True
 sample=0
 for _ in range(5):pic=canvas.draw()
 return np.asarray(pic,dtype=float)
cold=frame_with(0.)
warm=frame_with(1.)
assert abs(cold-warm).mean()<.3,abs(cold-warm).mean()
print('PASS spider contact',abs(cold-warm).mean())
canvas.close()
