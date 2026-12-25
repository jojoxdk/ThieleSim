"""Measure residual dome height relative to its own moving neck."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])

def dome():
 a=active.mesh
 rows=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
 ring=rows[a.parts['cone'][:48],:3]
 normal=np.cross(ring[0]-ring[24],ring[12]-ring[36])
 cap=rows[a.parts['cap']]
 return (cap[-1,:3]-ring.mean(0))@normal/np.linalg.norm(normal),cap[:,7].max()

for index in (40,41,94):
 load_preset(index)
 initialHeight,_=dome()
 for _ in range(6):aa=active.run(192)
 assert not aa[73,2] and dome()[1]<.001
 launch('Cap')
 for _ in range(75):aa=advance_motion(32)
 pressed,mark=dome()
 print(active.b.name,initialHeight,pressed,mark,aa[73,2],flush=True)
 assert aa[4,7]==0 and mark>0 and pressed<.94*initialHeight
 for _ in range(6):aa=active.run(128)
 assert dome()[0]<.95*initialHeight and not aa[67,15]
 repair_design()
 assert abs(dome()[0]-initialHeight)<1.e-6 and dome()[1]==0
canvas.close()
print('PASS')
