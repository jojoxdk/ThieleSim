"""Exercise the portable wire workgroup even on large Vulkan devices."""
import engine
from workmodel import *
from designs import library,HOME
for width in sorted({256,engine.wire_group}):
 engine.wire_group=width
 m=Model(library[HOME]);m.attach(m.b.fs,2.83)
 for _ in range(10):
  v=m.run(96)
  assert np.isfinite(v).all() and not v[73,2] and not v[67,15]
 print('wire group',width,'peak mm',v[334,5]*1000,'Pa',v[0,2],flush=True)
 assert v[334,5]>.001
 if width==256:baseline=v.copy()
 else:assert np.allclose(v[334,5],baseline[334,5],rtol=.001)
print('PASS')
