import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
canvas.draw();load_preset(boxbench.HOME);canvas.draw()
def shot(name):
 for _ in range(4):pic=canvas.draw()
 Image.fromarray(np.asarray(pic)).save('../'+name+'.png')
 return np.asarray(pic).copy()
inspect_part(18);shot('basket20')
inspect_part(10);hide=True;scale=1.
base=shot('plain20')
before=bytes(q.read_buffer(state))
glassCone=True;cone=shot('cone20')
glassCone=False;glassRoll=True;roll=shot('roll20')
glassCone=True;both=shot('both20')

assert bytes(q.read_buffer(state))==before
for a,b in [(cone,base),(roll,base),(both,roll),(both,cone)]:
 diff=np.count_nonzero(np.any(a!=b,axis=2))
 print('pixels changed',diff)
 assert diff>1000
canvas.close()
print('PASS')
