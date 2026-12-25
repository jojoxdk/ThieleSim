"""Refine stretched two-triangle bands while keeping their original cut masks.
Barycentric samples only. No independent particles, pressure or collision area.
"""
import numpy as np
from meshquality19 import aspects
def build(mesh,tri):
 p=mesh.p
 # Separate normal domains for the mounting face, rear, outside and
 # inside wall. Spokes and roll stitches must not bend the flange normals.
 rims=[]
 for prefix in mesh.prefixes:
  outer,inner=np.reshape(mesh.parts[prefix+'rim'],(2,48))
  foot,rear=np.reshape(mesh.parts[prefix+'flange'],(2,48))
  for tag,left,right in [(33,outer,inner),(34,foot,rear),(35,rear,outer),(36,inner,foot)]:
   ids=np.flatnonzero((tri[:,3]==18)&np.isin(tri[:,:3],np.r_[left,right]).all(axis=1))
   assert len(ids)==96 and np.array_equal(tri[ids[::2],0],np.roll(left,1))
   tri[ids,3]=tag
   rims.append((tag,left,right,ids,outer,inner,foot,rear))
 f=tri[:,:3];mat=tri[:,3];bad=aspects(p,tri)>5.6
 # band() and rectangular cabinet grids use opposite diagonal conventions.
 ix=np.flatnonzero((bad[:-1]|bad[1:])&(mat[:-1]==mat[1:])&np.isin(mat[:-1],[0,8,9,18,27,32]))
 # Imported facets are arbitrary CAD triangles, not rectangular bands.
 if mesh.b.printed:ix=ix[mat[ix]!=0]
 remove=np.zeros(len(tri),bool)
 samples=[];extra=[];lookup={};masks=[]
 def point(a,b,t,n):
  if t==0:return a
  if t==n:return b
  if a>b:a,b,t=b,a,n-t
  key=a,b,t,n
  if key not in lookup:
   lookup[key]=16384+len(samples);samples.append((a,b,t/n,a if t*2<n else b))
  return lookup[key]
 priority=(f[ix,1]==f[ix+1,0])&(f[ix,2]==f[ix+1,2])
 for h in np.r_[ix[priority],ix[~priority]]:
  if remove[h] or remove[h+1]:continue
  a,b,d=map(int,f[h]);u,c,v=map(int,f[h+1])
  if b!=u or v!=d:
   # Rotate reversed inner skins and perimeter returns into the
   # same a-b-d / b-c-d convention. Only split a shared diagonal.
   pair1=(a,b,d);pair2=(u,c,v)
   lone=set(pair1)-set(pair2)
   if len(lone)!=1:continue
   t=pair1.index(lone.pop());a,b,d=pair1[t:]+pair1[:t]
   t=pair2.index(b);u,c,v=pair2[t:]+pair2[:t]
   if v!=d:continue
  if a==c:continue
  q=p[[a,b,c,d]]
  lengths=np.linalg.norm(q-np.roll(q,-1,axis=0),axis=1)
  if lengths[1]+lengths[3]<lengths[0]+lengths[2]:
   a,b,c,d=b,c,d,a
   lengths=np.roll(lengths,-1)
  ratio=(lengths[1]+lengths[3])/max(1.e-9,lengths[0]+lengths[2])
  if ratio<3.7:continue
  if np.linalg.norm(q[1]-q[3])<.56*lengths.max():continue
  n=min(72,int(np.ceil(ratio/2.6)))
  if len(samples)+2*n>=15200 or len(extra)+len(tri)+2*n>=63600:continue
  # Damage falls back to the actual remaining triangular half when
  # even one edge fails. Never span a crack with an interpolated strip.
  mid=len(masks)+1
  masks.append([*tri[h,4:7],0]);masks.append([*tri[h+1,4:7],0])
  tri[h:h+2,7]=100000+mid
  for j in range(n):
   l=point(a,d,j,n);r=point(b,c,j,n)
   x=point(a,d,j+1,n);y=point(b,c,j+1,n)
   extra.extend(((l,r,x,mat[h],0,0,0,200000+mid),(r,y,x,mat[h],0,0,0,200000+mid)))
  remove[h:h+2]=True
 # Each bead follows a real three-point joint. Material coordinates
 # are evaluated on its two bonded surfaces, including the fracture IDs.
 thirds=[(0,0,0,0)]*len(samples)
 def bead(hub,inside,outside,gauge):
  if len(samples)+144>16384:raise ValueError('Too many skin samples')
  rows=[]
  for wa,wb in ((.92,.015),(.54,.34),(.014,.93)):
   row=[]
   for h,(a,b,c) in enumerate(zip(hub,inside,outside)):
    scale=gauge*(1+.042*np.sin(h*2.7)+.022*np.cos(h*1.3))
    t=wa*min(.85,scale/np.linalg.norm(p[a]-p[b]))
    u=wb*min(.85,scale/np.linalg.norm(p[a]-p[c]))
    row.append(16384+len(samples))
    samples.append((a,b,t,a));thirds.append((c,u,0,0))
   rows.append(row)
  def cut(i,j):return mesh.damage[tuple(sorted((i,j)))]
  for low,high in zip(rows,rows[1:]):
   for h in range(48):
    j=h-1;a,b=hub[h],hub[j]
    # The fillet samples both sheets. A split in either sheet or
    # separation of either footprint invalidates this segment.
    mid=len(masks)+1
    masks.append([cut(a,inside[h]),cut(b,inside[j]),cut(inside[h],inside[j]),0])
    masks.append([cut(a,outside[h]),cut(b,outside[j]),cut(outside[h],outside[j]),0])
    ids=(14,cut(a,b),0,0,200000+mid)
    extra.extend(((low[j],high[j],low[h],*ids),(low[h],high[j],high[h],*ids)))
 for prefix in mesh.prefixes:
  if prefix not in mesh.drives and mesh.b.pr.metal or prefix in mesh.drives and mesh.b.family in ("opposed","horn","phones"):continue
  cone=mesh.parts[prefix+'cone']
  bead(cone[:48],mesh.parts[prefix+'cap'][:48],cone[48:96],.032*mesh.centers[mesh.prefixes.index(prefix)][2])
  bead(cone[-48:],mesh.parts[prefix+'surround'][:48],cone[-96:-48],.024*mesh.centers[mesh.prefixes.index(prefix)][2])
 # Angular samples follow the moving chord. A small radial sagitta
 # correction comes from the local width of the flange, never a world axis.
 # Each broken quad falls back to the surviving mechanical triangles.
 div=min(3,(16384-len(samples))//(96*len(rims)),(65536-len(tri)-len(extra))//(96*len(rims)))
 if div<1:raise ValueError("Display capacity exceeded by mounting flanges")
 for tag,left,right,ids,outer,inner,foot,rear in rims:
  rows=[]
  for ring in (left,right):
   row=[]
   for h,a in enumerate(ring):
    j=(h+1)%48
    for k in range(div):
     t=k/div
     bulge=0.
     ref=a
     if ring is outer or ring is rear:
      ref=(inner if ring is outer else foot)[h]
      bulge=-2*t*(1-t)*np.sin(np.pi/48)**2/(.127 if ring is outer else .151)
     row.append(16384+len(samples))
     samples.append((a,ring[j],t,a if t<.5 else ring[j]))
     thirds.append((ref,bulge,0,0))
   rows.append(row)
  for h,(u,v) in enumerate(ids.reshape(-1,2)):
   mid=len(masks)+1
   def bond(x,y):return mesh.damage[tuple(sorted((x,y)))]
   # Release interpolated edges if their width reference separates.
   extraCuts=[bond(outer[h-1],inner[h-1]) if tag in (33,35) else 0,
              bond(rear[h-1],foot[h-1]) if tag in (34,35) else 0]
   masks.extend([[*tri[u,4:7],extraCuts[0]],[*tri[v,4:7],extraCuts[1]]])
   tri[[u,v],7]=100000+mid
   for k in range(div):
    j=((h-1)*div+k)%(48*div)
    a,b=rows[0][j],rows[0][(j+1)%(48*div)]
    c,d=rows[1][j],rows[1][(j+1)%(48*div)]
    extra.extend([(a,c,b,tag,0,0,0,200000+mid),(c,d,b,tag,0,0,0,200000+mid)])
 # Subdivide curved strips in the moving frame. Unevenly spaced
 # stations need chord-length weights to avoid a kink at the next span.
 def curved(x,y,z,div,previous):
  run=np.linalg.norm(p[x]-p[y])
  v=-np.linalg.norm(p[x]-p[z])/run if previous else 1.+np.linalg.norm(p[y]-p[z])/run
  rail=[x]
  for k in range(1,div):
   t=k/div
   rail.append(16384+len(samples))
   samples.append((x,y,t*(t-v)/(1-v),x if t<.5 else y))
   thirds.append((z,t*(t-1)/(v*(v-1)),0,0))
  return rail+[y]
 arcs={}
 for first,lo,hi,omit in getattr(mesh,'shellBands',()):
  u=first
  for h in range(len(lo)):
   if h in omit:continue
   u+=2
   if len(samples)+4>13500 or len(tri)+len(extra)+6>60000:break
   # Preserve straight chords where the socket meets the unrefined
   # circular border. Splitting just one side opens a hairline crack.
   if h in mesh.noseEdges or (h-1)%len(lo) in mesh.noseEdges:continue
   mid=len(masks)+1
   rails=[]
   for row,face in ((lo,u-2),(hi,u-1)):
    x,y,z=row[h-1],row[h],row[h-2]
    if (x,y) not in arcs:arcs[x,y]=curved(x,y,z,3,True)
    rails.append(arcs[x,y])
    masks.append([*tri[face,4:7],mesh.damage[tuple(sorted((x,z)))]])
   tri[u-2:u,7]=100000+mid
   ids=(tri[u-2,3],0,0,0,200000+mid)
   for k in range(3):
    l,r=rails[0][k:k+2];x,y=rails[1][k:k+2]
    extra.extend(((l,x,r,*ids),(x,y,r,*ids)))
 # Quadratic interpolation along each cooling fin, with independent
 # support cuts on the two rails bounding each narrow face.
 for first,rows in getattr(mesh,'finStrips',()):
  for j,(a,b) in enumerate(zip(rows,rows[1:])):
   if len(samples)+20>16000 or len(tri)+len(extra)+48>65000:break
   support=rows[j-1] if j else rows[2]
   rails=[curved(x,y,z,6,j>0) for x,y,z in zip(a,b,support)]
   for h in range(4):
    u=first+8*j+2*h
    mid=len(masks)+1
    for face,lane in ((u,h-1),(u+1,h)):
     edge=tuple(sorted(((a if j else b)[lane],support[lane])))
     masks.append([*tri[face,4:7],mesh.damage[edge]])
    tri[u:u+2,7]=100000+mid
    ids=(tri[u,3],0,0,0,200000+mid)
    for k in range(6):
     l,r=rails[h-1][k:k+2];x,y=rails[h][k:k+2]
     extra.extend(((l,r,x,*ids),(r,y,x,*ids)))
 # Round the microphone by sampling a quadratic through three consecutive
 # ring nodes. Return to the surviving physical facets if a support tears.
 if mesh.kit:
  arcs={}
  for start,row,nxt in mesh.micBands:
   n=len(row)
   if len(samples)+6*n>16384 or len(extra)+len(tri)+8*n>65536:break
   for ring in (row,nxt):
    if not ring or ring[0] in arcs:continue
    arc=[]
    for h,i in enumerate(ring):
     arc.append(i)
     for t in (.25,.5,.75):
      arc.append(16384+len(samples))
      j=ring[h-1]
      # Circle through the current ring, including the three-point cable.
      angle=2*np.pi/n
      radial=(1-np.cos(angle*t))/(1-np.cos(angle))
      along=np.sin(angle*t)/np.sin(angle)
      samples.append((i,j,.5*(radial+along),i if t<.5 else j))
      thirds.append((ring[(h+1)%n],.5*(radial-along),0,0))
    arcs[ring[0]]=arc
   def support(ring,h):return mesh.damage[tuple(sorted((ring[h],ring[(h+1)%n])))]
   for h in range(n):
    mid=len(masks)+1
    u=start+(2*h if nxt else h)
    v=u+1 if nxt else u
    masks.extend([[*tri[u,4:7],support(row,h)],[*tri[v,4:7],support(nxt,h) if nxt else 0]])
    tri[u:v+1,7]=100000+mid
    tag=tri[u,3]
    for k in range(4):
     left=h*4+k;right=left+1 if k<3 else 4*((h-1)%n)
     a,b=arcs[row[0]][left],arcs[row[0]][right]
     if nxt:
      c,d=arcs[nxt[0]][left],arcs[nxt[0]][right]
      extra.extend(((a,b,d,tag,0,0,0,200000+mid),(d,c,a,tag,0,0,0,200000+mid)))
     else:extra.append((b,a,tri[u,2],tag,0,0,0,200000+mid))
  import microphone
  microphone.connector(mesh,samples,thirds,extra)
  microphone.trim(mesh,samples,thirds,extra)
 # Replace each long conical brad fan by a cylindrical shank with
 # a short tapered point. Cross sections deform with the head and tip.
 nailByTip={ids[-1]:ids for ids,seat,point in mesh.fasteners}
 for ix in np.where(mat==26)[0]:
  face=tri[ix];i,tip,j=map(int,face[:3])
  if tip not in nailByTip:continue
  origin=nailByTip[tip][0]
  length=np.linalg.norm(p[tip]-p[origin]);gauge=np.linalg.norm(p[i,:2]-p[origin,:2])
  count=int(np.clip(np.ceil(length/(gauge*2.8)),2,40))
  if len(samples)+count*2>=16384 or len(extra)+len(tri)+count*2>=65536:continue
  l,r=i,j
  mid=len(masks)+1
  masks.extend([[mesh.damage[tuple(sorted((origin,tip)))],0,0,0],[0,0,0,0]])
  face[7]=200000+mid
  # One geometric patch per facet, carrying the original three cut IDs.
  for k in range(1,count):
   t=k/count*(1.-abs(p[origin,2]-p[i,2])/length)
   a=16384+len(samples);b=a+1
   for rim in (i,j):
    samples.append((rim,tip,t,rim if t<.5 else tip))
    # (rim + t * (tip-origin)) corrects the taper of a plain blend.
    thirds.append((origin,-t,0,0))
   extra.extend(((l,a,r,*face[3:]),(a,b,r,*face[3:])))
   l,r=a,b
  face[:3]=(l,tip,r)
 draw=np.vstack((tri,np.asarray(extra,'u4').reshape(-1,8)))
 sample=np.asarray(samples,'f').reshape(-1,4)
 rest=np.zeros((32768,4),'f');rest[:len(p),:3]=p;rest[:16384,3]=np.arange(16384)
 i,j=sample[:,:2].astype(int).T
 rest[16384:16384+len(samples),:3]=p[i]+sample[:,2:3]*(p[j]-p[i])
 rest[16384:16384+len(samples),3]=sample[:,3]
 third=np.array(thirds,'f').reshape(-1,4)
 rest[16384:16384+len(samples),:3]+=third[:,1:2]*(p[third[:,0].astype(int)]-p[i])
 if len(draw)>65536:raise ValueError("Display topology exceeds triangle capacity")
 rest[16384:16384+len(samples),:3]+=third[:,3:4]*(p[third[:,2].astype(int)]-p[i])
 return draw,np.hstack([sample,third]),rest,np.asarray(masks,'u4').reshape(-1,4)
