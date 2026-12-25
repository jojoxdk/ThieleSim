"""Start recording after preheat. Cross handle changes inside 96-sample audio blocks."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
canvas.draw()
launch('Heat')
preheat=3*120  # Three complete cycles of the 400 Hz fixture.
aa=active.run(preheat)
before=aa[1,4]
assert before>40
tape.ms=12
begin_recording(True)
for j in range(6):canvas.draw()
assert len(tape.frames)==6 and tape.frames[0][2][0,15]==preheat+96
assert tape.frames[0][2][1,4]>before and not tape.active
assert max(abs(tape.signal))>0 and not aa[73,2]
print('Hot start',before,'C / after',aa[1,4],'C / tick',aa[0,15],flush=True)
launch('Cap')
initialZ=params[4,2]
tape.ms=54
begin_recording(True)
for j in range(27):
 canvas.draw()
 assert active.tick==(j+1)*96
 assert len(tape.frames)==j+1 and np.isfinite(aa).all()
 if j==0:assert params[4,2]<initialZ
 if j==11:pressed=params[4,2]
 if j==12:assert pressed<params[4,2]<initialZ
 if j==18:assert params[4,2]>initialZ
assert not timeline and not tape.active and max(abs(tape.signal))>0
print('Handle schedule',active.tick,'peak Pa',max(abs(tape.signal)),flush=True)
# A new recording can start on any tick. Validate split PCM continuity
# by marching two independent batches through exactly one audio frame.
repair_design();params[5,0]=-1;params[9,1]=0;params[0,1]=1.
params[14,2]=1.;params[44,1]=1.
pcm[:96]=np.linspace(-.9,.9,96)
active.run(17)
a=active.run(79,17)
assert abs(a[0,0]-math.sqrt(2.)*pcm[95])<1e-5
tape.start(active);tape.ms=2;tape.capture(a)
assert np.any(tape.flow[0][1:17]) and np.any(tape.flow[0][17:])
print('PASS')
canvas.close()
