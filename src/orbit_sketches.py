"""Estimated Orbit studies from the supplied front sketches. Millimetres."""
import math
import numpy as np

# Half width, half height, corner exponent, overall depth. All are sealed.
sizes=[(36,36,2,56),(36,36,2,56),(33,33,5,54),(32,32,2,50),
       (35,35,6,62),(36,36,2,56),(57,32,3,51),(33,33,2,56),
       (33,33,2,49),(34,34,5,53)]
names=['Pedestal','Yoke','Cantilever','Halo','Rib','C stand','Capsule','Fins','Drum','Twin post']

def volume(shape):
 w,h,n,d=shape
 area=4*(w-3)*(h-3)*math.gamma(1+1/n)**2/math.gamma(1+2/n)
 # Allow for driver intrusion and rounded edges.
 return round((area*(d-7)-16000)*1e-6,4)

def loft(profile,n=48):
 # Closed contour of sections, beginning and ending on the axis
 # (or at the same ring for a hollow part).
 t=np.arange(n)*math.tau/n
 unit=np.array([np.cos(t),np.sin(t)]).T
 p=[];f=[];rows=[]
 for w,h,k,z in profile:
  if w==0:
   rows.append([len(p)]*n)
   p.append((0.,0.,z))
  else:
   xy=unit/np.linalg.norm(unit,ord=k,axis=1)[:,None]*[w,h]
   rows.append(list(range(len(p),len(p)+n)))
   p.extend(np.column_stack([xy,np.full(n,z)]))
 if profile[0][0]:rows.append(rows[0])
 for a,b in zip(rows,rows[1:]):
  for j in range(n):
   i,l,r,s=a[j-1],a[j],b[j-1],b[j]
   if i!=l:f.append([i,l,r])
   if s!=r:f.append([l,s,r])
 return np.array(p),np.array(f)

def parts(number):
 w,h,k,d=sizes[number-1]
 # Front sealing land around a 42 mm aperture and a 4 mm baffle.
 shell=[(0,0,2,-d),(w*.5,h*.5,k,-d),(w-3,h-3,k,-d)]
 shell.extend((w,h,k,z) for z in np.linspace(3-d,-3,9))
 shell.extend([(w-3,h-3,k,0),(25,25,2,0),(21,21,2,0),(21,21,2,-4)])
 shell.extend((w-3,h-3,k,z) for z in np.linspace(-4,3-d,9))
 shell.extend([(w*.5,h*.5,k,3-d),(0,0,2,3-d)])
 yield 'Chamber',*loft(shell),np.array([0.,0.,1.])
 def solid(center,x,y,length,axis=1,power=6):
  prof=[(0,0,2,-length/2)]
  prof.extend((x,y,power,z) for z in np.linspace(-length/2,length/2,max(2,math.ceil(length/8)+1)))
  prof.append((0,0,2,length/2))
  p,f=loft(prof,24)
  p[:,[axis,2]]=p[:,[2,axis]]
  return 'Base support',p+center,f,np.eye(3)[axis]
 z=-d/2
 if number==1:
  yield solid([0,-54,z],3.5,3.5,36,power=2)
  yield solid([0,-75,z],30,30,6,power=2)
 elif number in (2,3,8):
  for s in ([1] if number==3 else [-1,1]):
   if number==2:yield solid([s*40,0,z],5,5,8,0,2)
   edge=44 if number==2 else w
   half=4 if number==3 else 2.5
   top=6 if number==2 else 31
   yield solid([s*(edge+half),(top-70)/2,z],half,12 if number==2 else 23,70+top)
  if number!=8:yield solid([0,-73,z],49 if number==2 else 41,23,6)
 elif number==4:
  for s in [-1,1]:yield solid([s*43,0,z],3,3,22,0,2)
  p,f=loft([(54,54,2,-9),(59,59,2,-9),(59,59,2,9),(54,54,2,9)],72)
  yield 'Base hoop',p+[0,0,z],f,np.array([0.,0.,1.])
  yield solid([0,-61,z],15,12,4)
 elif number==5:
  for x in (-25,25):
   for t in (-19,19):
    bottom=-h*(1-abs(x/w)**k)**(1/k)
    yield solid([x,bottom-6,z+t],3,3,12,power=2)
  for s in [-1,1]:
   for y in range(-21,22,7):
    edge=w*(1-abs(y/h)**k)**(1/k)
    yield solid([s*(edge+1.2),y,z],1.2,1.1,d-12,2)
 elif number==6:
  yield solid([-40,0,z],4,4,8,0,2)
  yield solid([-47,-28,z],3,15,66)
  yield solid([-5,-64,z],45,21,6)
 elif number==7:
  yield solid([0,-45,z],5,7,26)
  yield solid([0,-62,z],49,20,8,power=3)
 elif number==9:
  yield solid([0,-36,z],35,35,6,power=2)
  yield solid([0,-56,z],34,34,34,power=2)
 else:
  for x in (-12,12):
   bottom=-h*(1-abs(x/w)**k)**(1/k)
   yield solid([x,(bottom-65)/2,z],3,3,65+bottom,power=2)
  yield solid([0,-69,z],39,23,8,power=3)

