"""Import/reload both mesh formats and check air connectivity at two spacings."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import numpy as np
import printmesh,printcheck,assembly
from designs import library

with TemporaryDirectory() as td:
 printmesh.folder=folder=Path(td)
 # Deliberately place the face behind the bed origin. The imported STL
 # and a translated 3MF component should yield the same speaker.
 with ZipFile(printmesh.archive) as z:
  original=z.read('work/Pocket/Tower.stl')
 (folder/'test.stl').write_bytes(original)
 p,f=printmesh.stl(original)
 vertices=''.join('<vertex x="%s" y="%s" z="%s"/>'%tuple(q) for q in p)
 triangles=''.join('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(t) for t in f)
 with ZipFile(folder/'test.3mf','w') as z:
  z.writestr('Metadata/project_settings.config','{"layer_height":"0.22","line_width":"0.46","wall_loops":"5","sparse_infill_density":"12%","filament_type":["PETG"],"machine_start_gcode":"ignored"}')
  z.writestr('3D/3dmodel.model',f'<model unit="millimeter"><resources><object id="1"><mesh><vertices>{vertices}</vertices><triangles>{triangles}</triangles></mesh></object><object id="2"><components><component objectid="1" transform="1 0 0 0 1 0 0 0 1 17 13 0"/></components></object></resources><build><item objectid="2"/></build></model>')
 assert printmesh.profile('test.3mf')==dict(layer=.22,line=.46,walls=5,infill=12.,panel=9)
 models=[]
 for name,x,y in [('test.stl',0.,0.),('test.3mf',17.,13.)]:
  b=replace(printmesh.custom(library[3],name,3),cx=x,cy=y,cz=185.,outer=50.2/.937,holes=4,clocking=6)
  assembly.save(folder/'test.json',b,80.,1.)
  b2,hz,v=assembly.load(folder/'test.json')
  assert b2==b
  a=assembly.Assembly(b)
  models.append(a)
  assert len(a.mounts)==4 and len(a.printBonds)>1000
  print(name,b.box(),a.printReport,flush=True)
 assert np.allclose(models[0].p,models[1].p,atol=1.e-6)
 assert np.allclose(models[0].mass,models[1].mass)
 rotated=assembly.Assembly(replace(b,layer_axis=1))
 assert np.allclose(rotated.p,a.p)
 assert any(rotated.pairs[e][3]!=a.pairs[e][3] for e in a.printBonds)
 d=assembly.Assembly(replace(b,bond=.3))
 assert any(d.pairs[e][1]<a.pairs[e][1] for e in a.printBonds if a.pairs[e][3]==17)
 for fail in ('../test.stl','unknown.stl','bad.exe'):
  try:printmesh.source(fail)
  except ValueError:pass
  else:raise AssertionError(fail)
 try:printmesh.inspect(p,f[:-1])
 except ValueError:pass
 else:raise AssertionError('Open surface accepted')
for i,b in enumerate(library):
 if not b.printed:continue
 scans=[printcheck.audit(b,h) for h in (2.,1.25)]
 for info in scans:
  assert not info['odd_rays'] and info['center_clear'],(i,info)
 print(i,b.alias,[(round(d['grid_mm'],2),round(d['overlap_ml'],3),d['reaches_exterior']) for d in scans],flush=True)
print('PASS')
