"""Generator → GPU current/pressure → recorded channels → movable microphone."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
def tick():
 t=canvas.draw()
 assert t is not None
tick();tick()
for design in [boxbench.HOME,0,1,2,39]:
 load_preset(design);tick()
 deck.install('After Hours',player.demo());deck.live=False;music=True;running=True
 autoBatch=False;steps=31
 for _ in range(4):tick()
 assert deck.pos==124 and active.tick==124 and abs(aa[0,1])>0
 np.testing.assert_allclose(aa[0,0],params[0,1]*math.sqrt(2)*deck.song[123].mean(),rtol=1e-4)
 before=aa.copy()
 # Opening the draft must preserve the running solver, even after cancel.
 running=False;boxbench.opened=True;boxbench.select(3)
 tick();tick()
 wait_for_preview()
 assert draft.model.tick>0
 boxbench.opened=False;tick();tick()
 assert active.tick==124 and np.array_equal(before,aa)
 repair_design();deck.pos=0;tape.ms=12;tape.start();running=True
 for _ in range(6):tick()
 assert len(tape.frames)==6 and deck.pos==576
 assert max(abs(tape.signal))>0
 print(design,'Pa',max(abs(tape.signal)),'recorded',deck.pos,flush=True)
 v=tape.show(3)
 assert v[0,15]==384
 repair_design();music=False;plug=1;running=True;steps=96
 tick()
 assert abs(aa[0,0]-120*math.sqrt(2)*math.sin(math.tau*60*96/48000))<.005
 plug=0
print('PASS')
