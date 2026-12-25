"""Time Full 3D with the workbench drawn at 1080p, excluding warm-up."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
totaltime=seconds=0
for ix in (40,39,0):
 boxbench.select(ix);apply_design(False)
 running=True
 for _ in range(30):canvas.draw()
 start=active.tick;t0=time.perf_counter()
 for _ in range(120):canvas.draw()
 elapsed=time.perf_counter()-t0
 simulated=(active.tick-start)/48000
 print(ix,120/elapsed,simulated/elapsed,simulated,elapsed,flush=True)
 totaltime+=elapsed;seconds+=simulated
print('average',seconds/totaltime,flush=True)
tape.ms=120
t0=time.perf_counter()
begin_recording(False)
while tape.active:canvas.draw()
print('bake',len(tape.frames)*.002,time.perf_counter()-t0,flush=True)
