"""Indexed terminal geometry for every assembly. SI units."""
import math
import numpy as np

def binding_post(center,radius,side):
 # A crimp eye on the inside face, insulating collar, brass contact on the rear.
 # Center points belong to the front and rear caps; no rigid kinematic parent.
 theta=np.arange(8)*math.tau/8
 xy=np.column_stack((np.cos(theta),np.sin(theta),np.zeros(8)))
 pts=[xy*scale+(0.,0.,z) for scale,z in [(1.,0.),(1.,-1.04),(.59,-1.21)]]
 pos=np.vstack([*pts,[0,0,0],[0,0,-1.21]])*radius+center
 faces=[];links=set()
 def edge(i,j):links.add(tuple(sorted((i,j))))
 def tri(i,j,k,tag):
  faces.append((i,j,k,tag))
  for a,b in [(i,j),(j,k),(k,i)]:edge(a,b)
 for h in range(8):
  g=(h+1)%8
  tri(24,h,g,25)
  tri(25,g+16,h+16,25)
  for z in (0,8):
   a,b=h+z,g+z
   tri(a,a+8,b,23+side);tri(b,a+8,b+8,23+side)
   edge(a,b+8)
  edge(h,25);edge(h+16,24)
 edge(24,25)
 return pos,faces,sorted(links)

def lead_end(angle,radius,cy,depth):
 return np.array([radius*math.cos(angle),cy+radius*math.sin(angle),depth])


def brad(head,sign,radius,depth):
 # Pressed countersunk steel, modeled as a triangulated head and tapered point.
 count=7
 theta=np.arange(count)*math.tau/count
 xy=np.column_stack((np.cos(theta),np.sin(theta),np.zeros(count)))
 pts=np.vstack([[0,0,.00016*sign],xy*radius+[0,0,.00010*sign],
                xy*(radius*.41)-[0,0,.00085*sign],[0,0,-depth*sign]])+head
 tris=[]
 for h in range(1,count+1):
  g=h%count+1
  tris.extend([(0,h,g),(h,h+count,g),(g,h+count,g+count),(h+count,len(pts)-1,g+count)])
 bonds={tuple(sorted((i,j))) for tri in tris for i,j in zip(tri,tri[1:]+tri[:1])}
 bonds.add((0,len(pts)-1))
 return pts,tris,sorted(bonds)

def ferrite(outer,inner,front,back,cy=0.):
 """24 closed, irregular eight-node cells with separately breakable interfaces.
 Indices 0..3 on the face toward the cone. 4..7 on the rear face.
 Interfaces have an adhesive-sized initial gap so they never z-fight.
 """
 vertices=[];faces=[];ceramic=[];bonds=[]
 for h in range(24):
  offset=h*8
  for k in range(8):
   corner=k%4
   spoke=h+(corner in (1,2))
   r=outer if corner<2 else inner
   theta=math.tau*spoke/24
   theta+=.022*math.sin(7*theta+(.8 if k>=4 else 0)+(1.1 if r==inner else 0.))
   theta+=.00028*(1 if spoke==h else -1)
   vertices.append([r*math.cos(theta),cy+r*math.sin(theta),front if k<4 else back])
  for a,b,c,d,m in [(0,1,2,3,9),(4,7,6,5,9),(0,4,5,1,9),(2,6,7,3,9),(3,7,4,0,27),(1,5,6,2,27)]:
   faces.extend([(offset+a,offset+b,offset+c,m),(offset+a,offset+c,offset+d,m)])
  for i in range(8):
   for j in range(i):ceramic.append((offset+i,offset+j))
  nxt=(offset+8)%192
  for i,j in [(1,0),(2,3),(5,4),(6,7)]:
   bonds.append((offset+i,nxt+j))
 return np.asarray(vertices),faces,ceramic,bonds

def socket_head(center,radius):
 # Low-profile countersunk socket head with a recessed hex keyway.
 theta=np.arange(6)*math.tau/6
 xy=np.column_stack((np.cos(theta),np.sin(theta),np.zeros(6)))
 pts=np.vstack([xy*rr+[0,0,z] for rr,z in ((1.,0.),(.94,.32),(.44,.32),(.44,.09))]+[[0.,0.,.09]])*radius+center
 faces=[];bonds=set()
 for h in range(6):
  g=(h+1)%6
  for b in (0,6,12):
   i,j=b+h,b+g
   mat=28 if b<12 else 29
   faces.extend([(i,j,i+6,mat),(i+6,j,j+6,mat)])
  faces.append((18+h,18+g,24,29))
  # Solid steel under the socket ties each upper corner to the
  # shank. The thin side wall alone is a poor path for clamp loads.
  for offset in (0,6,12):bonds.add((h+offset,24))
 for i,j,k,tag in faces:
  for l,r in [(i,j),(j,k),(k,i)]:bonds.add(tuple(sorted((l,r))))
 return pts,faces,sorted(bonds)

def captive_nut(a,prefix,c,head,front,back,d):
 """Flanged captive hex nut, through shaft and thread load path in SI."""
 theta=np.arange(6)*math.tau/6
 xyz=np.column_stack((np.cos(theta),np.sin(theta),np.zeros(6)))
 def ring(r,z):return c+d*(xyz*r+[0,0,z])
 def tie(x,y):a.join(x,y,1.e6,.67)
 def sleeve(lo,hi,tag=28):
  for h in range(6):
   i,j,k,l=lo[h-1],lo[h],hi[h-1],hi[h]
   a.faces.extend(((i,k,j,tag),(k,l,j,tag)))
   for x,y in ((i,k),(k,l),(i,j),(k,j),(i,l)):tie(x,y)
 # Hex flats and annular rear face. The washer bears on both baffle skins.
 bore=.51
 hexR=.96
 volume=((1.5*math.sqrt(3)*hexR**2-math.pi*bore**2)*.80+math.pi*(1.22**2-bore**2)*.18)*d**3
 mass=7850*volume
 hub=a.add(prefix+'nut',[c-[0,0,.5*d]],mass*.55)[0]
 pts=np.vstack([ring(1.22,0),ring(hexR,-.18),ring(hexR,-.98),ring(bore,-.98)])
 ids=a.add(prefix+'nut',pts,.45*mass)
 for k in range(3):sleeve(ids[6*k:6*k+6],ids[6*k+6:6*k+12])
 for h,i in enumerate(ids):
  tie(i,hub)
  if h<6:tie(i,back)
 tie(hub,front)
 if front!=back:tie(hub,back)
 # The bolt stays on the flange side when its threads strip.
 height=a.p[head[24]][2]-c[2]
 shank=7850*math.pi*(.5*d)**2*(height+1.4*d)
 a.mass[head[24]]+=shank*.76
 ids=a.add(prefix+'shank',np.vstack([ring(.49,height/d-.25),ring(.49,-1.4)]),shank*.24)
 sleeve(ids[:6],ids[6:],29)
 for h,i in enumerate(ids):
  tie(i,head[24]);tie(i,head[h%6])
 for h in range(1,5):
  a.faces.append((ids[6],ids[7+h],ids[6+h],28))
  tie(ids[6],ids[6+h]);tie(ids[6],ids[7+h])
 # One condensed beam between the head and engaged nut. The first
 # limit is tensile capacity of the root or local panel bearing.
 area=math.pi*(.4*d)**2
 capacity=min(240.e6*area,18.e6*math.pi*d*d*(1.22**2-.5**2))
 a.join(head[24],hub,200.e9*area/(height+.5*d),capacity,axis=6 if prefix else 5)
 return hub
