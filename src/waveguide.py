"""SI centre lines shared by the physical shell and rear-wave model."""
import numpy as np
from functools import lru_cache
from dataclasses import dataclass

@dataclass(frozen=True)
class Head:
 name:str
 y:float
 depth:float
 length:float
 diameter:float
 body:float
 re:float
 le:float
 bl:float
 mms:float
 fs:float
 qm:float
 copper:float

# Estimated small signal and winding properties. Independent direct amplifier inputs.
heads=(
 Head('Lower mid',.271,.022,1.0521,.100,.085,5.8,.00022,5.4,.0062,102.,3.5,.00145),
 Head('Upper mid',.380,.055,.703,.050,.048,5.6,.000075,3.2,.0011,430.,2.8,.00043),
 Head('Tweeter',.45236365,.082,.427,.025,.030,5.2,.000027,2.1,.00028,1200.,2.,.00012))
size=(430.,1210.,1105.)
floor=.728
wall=.010
@lru_cache(None)
def scroll(count):
 # The first tangent follows the motor axis. Match the tangent at the
 # logarithmic scroll and redistribute sections by physical arc length.
 t=np.linspace(0.,17.,3001)
 decay=.151
 depth=.50
 d=np.linspace(0.,depth,401)[:-1]
 r=np.exp(-decay*t)
 y=decay*.344/.46*d**2/depth*(1.-d/depth)
 points=np.column_stack((np.r_[d,depth+.46*r*np.sin(t)],np.r_[y,.344*(r*np.cos(t)-1)]))
 arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
 dist=np.linspace(0,arc[-1],count)
 path=np.column_stack([np.interp(dist,arc,x) for x in points.T])
 radius=np.interp(dist,[0,.05,.15,.32,.52,.94,1.35,1.72,2.13,2.5,2.8,3.2],
                        [.169,.198,.215,.206,.182,.148,.117,.092,.065,.043,.026,.014])
 return dist,path,radius

def height(d,r):
 return r*np.interp(d,[0,.14,.25,.42,.8,1.1,1.38,1.62,1.9,2.1,2.30,2.50,2.72,2.94,3.1],
                       [1.,.92,.94,.83,.88,.94,.77,.92,.93,.85,.84,.79,.91,.98,.92])

# Finite volume line. Each cell has compressibility, each interface has
# inertance and a resistive term increasing towards the wool-packed tip.
@lru_cache(None)
def line(n=64):
 dist,path,r=scroll(n+1)
 area=np.pi*(r-wall)*(height(dist,r)-wall)
 dx=dist[1]
 cells=dx*.5*(area[1:]+area[:-1])
 cells[:4]*=.78  # estimated displacement by basket, pole and magnet
 return cells,dx/area[1:-1],120.+2200.*(dist[1:-1]/dist[-1])**2
def impedance(s,rho,c,damping):
 cells,inert,loss=line()
 z=1/(s*cells[-1]/(rho*c*c))
 for v,m,r in reversed(list(zip(cells,inert,loss))):
  z=1/(s*v/(rho*c*c)+1/(z+rho*m*(s+damping*r)))
 return z

# Equal logarithmic progression of mouth area. A rounded rectangle
# develops from the circular throat. Its cross section is shared by the
# mechanical shell, response chart and finite volume model.
@lru_cache(None)
def horn():
 t=np.linspace(0,1,25)
 x=.0127*(.134/.0127)**t
 y=.0127*(.083/.0127)**t
 angle=np.arange(48)*np.pi/24
 u=np.column_stack([np.cos(angle),np.sin(angle)])
 power=2+4*t[:,None,None]
 profile=u/(np.abs(u)**power).sum(axis=2,keepdims=True)**(1/power)
 points=profile*np.stack([x,y],axis=1)[:,None,:]
 a,b=points.transpose(2,0,1)
 area=.5*np.sum(a*np.roll(b,-1,axis=1)-b*np.roll(a,-1,axis=1),axis=1)
 dx=.216/24
 return points,area,dx

def horn_load(s,rho,c,damping):
 _,area,dx=horn()
 z=rho*c/area[-1]
 transmission=1.
 for a,b in reversed(list(zip(area,area[1:]))):
  series=z+rho*dx*(s+70*damping)/b
  z=1/(s*dx*.5*(a+b)/(rho*c*c)+1/series)
  transmission*=z/series
 return z,transmission
