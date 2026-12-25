"""Library, pressure closure, special mounts, editable driver and saved design."""
from collections import Counter
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from assembly import Assembly,save,load
from designs import library,solve

def connected(a):
 adjacent=[[] for _ in range(a.count)]
 for i,j in a.pairs:
  adjacent[i].append(j);adjacent[j].append(i)
 seen={0};stack=[0]
 while stack:
  for i in adjacent[stack.pop()]:
   if i not in seen:seen.add(i);stack.append(i)
 assert len(seen)==a.count,Counter(a.labels[i] for i in range(a.count) if i not in seen)

def shapes():
 assert len(set(b.name for b in library[42:]))>=72
 for i,b in enumerate(library):
  assert np.isclose(solve(b,b.test_hz,b.xmax_volts)[2],b.xmax)
  assert b.xmax_watts>0
  if i<42 and not b.moulded:continue
  a=Assembly(b)
  connected(a)
  if b.printed:
   assert np.allclose(np.ptp(a.p[a.parts['cabinet']],axis=0)*1000,b.box(),atol=1.5)
   assert len(a.printReport)==len(a.printAxes)
  elif b.moulded:
   assert np.allclose(np.ptp(a.p,axis=0)*1000,b.box(),atol=.0001)
  if b.family=='opposed':
   # Balance the pressure integral on both domes and on the shell.
   total=a.load[:,4:7].sum(0)+[0.,0.,a.load[:,0].sum()]
   assert np.linalg.norm(total)<1.e-6
   assert a.headAxes==[(0.,0.,-1.),(1.,0.,0.),(1.,0.,0.)]
   edge=a.parts['cone'][-48:]
   rear=a.heads[0][3]
   assert np.isclose(a.p[edge[0],0],a.p[rear[0],0])
   assert np.isclose(a.p[a.parts['cap'][-1],2]-a.p[a.heads[0][-1],2],b.box()[2]*.001)
  if b.capacitor:
   plain=replace(b,capacitor=0.)
   assert solve(b,10.,1.)[2]<solve(plain,10.,1.)[2]
  if b.resistance:
   assert b.vent_loss>replace(b,resistance=0.).vent_loss

def edit():
 with TemporaryDirectory() as folder:
  path=Path(folder)/'modified.json'
  for b in (library[43],library[46],library[-1]):
   changed=replace(b,re=b.re*1.08)
   save(path,changed,b.test_hz,1.)
   restored,hz,volts=load(path)
   assert restored==changed and restored.family==b.family
   # With Qes fixed, changing Re scales Bl and the required voltage.
   # Dissipated watts at the prescribed excursion are invariant.
   assert not np.isclose(restored.xmax_volts,b.xmax_volts)
   assert np.isclose(restored.xmax_watts,b.xmax_watts)
   assert not np.isclose(Assembly(restored).bl,Assembly(b).bl)

if __name__=='__main__':
 shapes()
 edit()
 print('PASS')
