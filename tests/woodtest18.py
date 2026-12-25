from woodstudy18 import test
import numpy as np
walnut=[test(0,angle,'stretch',[.1,2.,5.]) for angle in (0,1)]
assert walnut[0][0,-1]==walnut[1][0,-1]==0
assert walnut[1][2,0]>walnut[0][2,0]
mdf=[test(1,angle,'stretch',[.1,2.,5.]) for angle in (0,1)]
np.testing.assert_allclose(*mdf,rtol=.005,atol=.003)
ply=test(3,0,'peel',[.1,2.,5.,10.,20.])
assert ply[0,1]==0 and ply[-1,1]>0 and ply[2,3]>0
hit=test(0,0,'impact',[2.,10.,20.])
assert hit[0,-1]==0 and hit[1,0]>0 and hit[1,4]>0 and hit[1,2]>0
print('PASS')
