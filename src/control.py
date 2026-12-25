"""Local, newline-delimited MCP transport. All tools share one offscreen workbench."""
import base64,json,math,sys
from pathlib import Path
from dataclasses import replace,asdict
import numpy as np
import chambers,assembly,designs,microphone,views
from materials import panels,cone_names

def schema(kind,**kwargs):return {'type':kind,**kwargs}
def number(lo,hi):return schema('number',minimum=lo,maximum=hi)
def count(lo,hi):return schema('integer',minimum=lo,maximum=hi)
def choice(values):return schema('string',enum=list(values))
def obj(fields,required=()):return schema('object',properties=fields,additionalProperties=False,required=list(required))
def check(data,spec,label):
 kind=spec['type']
 if kind=='object':
  if not isinstance(data,dict):raise ValueError(label+' must be an object')
  allowed=spec['properties']
  missing=set(spec['required'])-data.keys()
  if missing:raise ValueError('Missing '+', '.join(sorted(missing)))
  for k,x in data.items():
   if k not in allowed:raise ValueError('Unknown '+label+' field '+k)
   check(x,allowed[k],k)
 elif kind=='string':
  if not isinstance(data,str) or len(data)>spec.get('maxLength',256) or data not in spec.get('enum',[data]):raise ValueError('Invalid '+label)
 elif kind=='boolean':
  if type(data)!=bool:raise ValueError(label+' must be boolean')
 elif type(data) not in (float,int) or kind=='integer' and type(data)!=int or not spec['minimum']<=data<=spec['maximum']:
  raise ValueError(f"{label} must be {kind} from {spec['minimum']} to {spec['maximum']}")

def install(app):
 tools={}
 def expose(name,description,fields=None,required=()):
  def register(fn):
   tools[name]=(dict(name=name,description=description,inputSchema=obj(fields or {},required)),fn)
   return fn
  return register
 lib=designs.library
 label=schema('string',maxLength=48)
 drive={'hz':number(8,10000),'volts':number(0,1000)}
 def filename(name):
  if not name.strip() or name.strip()!=name or name.endswith('.') or not all(c.isalnum() or c in ' _-' for c in name) or name.casefold()=='last applied':raise ValueError('Use letters, numbers, spaces, hyphen or underscore')
  path=app.boxbench.folder/(name+'.json')
  if path.is_reserved() or path.is_symlink():raise ValueError('Reserved filename')
  return path
 @expose('catalog','Search factory designs by name, driver or enclosure. Lists saved workbench files too.',{'search':label})
 def catalog(search=''):
  return dict(designs=[dict(id=i,name=b.name,model=designs.DATA[b.driver][0],litres=b.V) for i,b in enumerate(lib)
                      if search.casefold() in (b.name+' '+designs.DATA[b.driver][0]).casefold()],
              saved=sorted(p.stem for p in app.boxbench.folder.glob('*.json') if p.stem!='Last applied'))
 @expose('controls','Available materials, driver parameters, presets, parts, experiments and units.')
 def controls():
  return dict(layout=chambers.names,pair=chambers.pairs,loading=designs.TYPES[:4],panel=[p.name for p in panels],cone=cone_names,roll=assembly.rolls,finish=['raw','walnut','slate'],
              radiator=[p.name for p in designs.radiators],experiments=[(k,n) for n,k,_ in app.cards],
              units='layout and pair use zero-based indices. front_l, middle_l in litres. bore_a/b/c and duct_a/b/c, path_mm in mm. outer, wall, w, gap, length, pitch and xmax in mm. V and vas in litres. sd in cm². fs in Hz, re ohms, le mH. ballast in grams per passive. qm and qe are Qms and Qes.',
              layer_axis=['Print bed','Driver X','Driver Y','Driver Z'],
              parts={k:len(v) for k,v in app.active.mesh.parts.items()})
 @expose('status','Current assembly, measured GPU telemetry and microphone position.')
 def status():
  a=app.active.mesh;v=app.aa
  run=app.powerRun
  measurement=None
  if run is not None:
   watts,volts=run.reading()
   measurement=dict(complete=run.done,held=run.passed,target_w=run.target,mean_w=float(watts),rms_v=float(volts),
                    cycles=run.cycle,thd_pct=float(run.spectrum[0]) if run.spectrum else None,
                    residual_pct=float(run.spectrum[1]) if run.spectrum else None)
  return dict(name=a.b.name,design=asdict(a.b),chamber_pa=v[7,12:15].tolist() if a.b.layout else [],port_m_s=float(v[7,15]) if a.b.layout else float(v[0,10]),power_test=measurement,back_emf_v=float(v[3,9]),
              input_w=float(v[0,0]*v[0,1]),pole_mm=a.b.pole_diameter,
              pole_m_s=float(v[7,8]),gap_m_s=float(v[7,9]),under_cap_pa=float(v[7,4]),gap_w=float(v[7,10]),gap_j=float(v[7,11]),immunity=int(app.params[10,3]),drive=app.params[0,:2].tolist(),tick=app.active.tick,nodes=a.count,bonds=len(a.damage),
              pressure_pa=float(v[0,2]),cone_mm=float(v[0,6]*1000),voltage=float(v[0,0]),amps=float(v[0,1]),temperature_C=float(v[1,4]),
              cuts=int(v[73,2]),open_circuit=bool(v[67,15]),mic_m=app.tape.mic.tolist(),kit=a.kit)
 params={k:number(*v) for k,v in assembly.limits.items()}
 params.update(alias=label,layer_axis=count(0,3),holes=count(0,12),clocking=count(0,11),layer=number(.04,1),line=number(.1,2),walls=count(1,50),infill=number(0,100),
               seam=number(-180,180),moisture=number(0,1),bond=number(.05,1.25),coupon=number(0,200),ambient=number(-20,100),
               angle=count(0,24),cx=number(-3000,3000),cy=number(-3000,3000),cz=number(-3000,3000))
 params.update(layout=count(0,len(chambers.names)-1),pair=count(0,3),front_l=number(.001,25000),middle_l=number(.001,25000),
               path_mm=number(20,25000),flare=number(1,25))
 params.update({f'{key}_{i}':number(1,12000) for i in 'abc' for key in ('bore','duct')})
 params.update(kind=count(0,3),cone=count(0,len(cone_names)-1),panel=count(0,len(panels)-1),roll=count(0,len(assembly.rolls)-1),
               finish=count(0,2),cone_mm=number(0,3),quantity=count(1,2),radiator=count(0,len(designs.radiators)-1),
               pitch=number(0,900),braced=count(0,1),grain=count(0,1),capacitor=number(0,100000),resistance=number(0,2000),damping=number(.1,4),feed=count(0,4))
 def apply_design(b,hz,volts,kit=None):
  assembly.validate(b,hz,volts)
  model=app.workmodel.Model(b,kit)
  app.boxbench.b=b;app.boxbench.hz=hz;app.boxbench.volts=volts
  app.apply_design(False,model)
  if app.active is not model:raise ValueError(app.boxbench.message)
 @expose('prints','List available STL and 3MF files, print examples, and orientation codes.')
 def prints():
  import printmesh
  return dict(folder=str(printmesh.folder),files=sorted(p.name for p in printmesh.folder.glob('*') if p.suffix.lower() in ('.stl','.3mf')),
              examples=[(j,b.name) for j,b in enumerate(lib) if b.printed],front=['+Z','-Z','+Y','-Y','+X','-X'])
 @expose('inspect_print','Check assembled print geometry and report approximate voxel connectivity and loaded bond damage.',{'spacing':number(.25,5)})
 def inspect_print(spacing=1.5):
  import printcheck
  m=app.active;a=m.mesh
  report=printcheck.audit(m.b,spacing)
  v=app.aa
  report.update(parts=a.printReport,in_layer_breaks=int(v[6,0]),layer_breaks=int(v[6,1]),leak_mm2=float(v[6,2]),damage=float(v[6,3]))
  values=np.frombuffer(app.q.read_buffer(app.grid,600000*4,4*(len(a.damage)+1)),'f')
  edges=sorted((float(values[a.damage[e]]),e) for e in a.printBonds if values[a.damage[e]]>0)
  report['worst']=[dict(damage=d,location_rest_mm=(500*(a.p[i]+a.p[j])).tolist(),layer=a.pairs[i,j][3]==17) for d,(i,j) in edges[:-13:-1]]
  return report
 @expose('design','Customize a factory id, saved file or the current design. Default validates and predicts without applying. apply resets the private workbench. Use controls for units.',
         dict(id=count(0,len(lib)-1),mesh=schema('string',maxLength=120),front=count(0,5),use_profile=schema('boolean'),saved=label,changes=obj(params),apply=schema('boolean'),**drive))
 def design(id=None,saved=None,changes=None,apply=False,hz=None,volts=None,mesh=None,front=0,use_profile=False):
  if id is not None and saved:raise ValueError('Choose one starting design')
  b=lib[id] if id is not None else app.active.b
  f,v=b.audition if id is not None else map(float,app.params[0,:2])
  if saved:b,f,v=assembly.load(filename(saved))
  changes=dict(changes or {})
  if mesh:
   import printmesh
   if b.moulded and not b.printed:raise ValueError('Choose a conventional driver first')
   b=printmesh.custom(b,mesh,front)
  profile={}
  if b.print_file:
   import printmesh
   profile=printmesh.profile(b.print_file)
  if use_profile:
   if not profile:raise ValueError('No supported print settings in this file')
   b=replace(b,**profile)
  if 'layout' in changes or 'pair' in changes:
   layout=changes.pop('layout',b.layout or 2)
   pair=changes.pop('pair',b.pair)
   if layout==7 and pair not in (0,2):raise ValueError('Three chambers require an opposing pair')
   b=chambers.configure(b,layout,pair)
  if 'kind' in changes and changes['kind']!=b.kind:
   if b.moulded and not b.print_file:raise ValueError('Start from a panel design for loading changes')
   if not b.print_file:b=app.boxbench.change_loading(b,changes.pop('kind'))
  if 'panel' in changes:changes.setdefault('wall',panels[changes['panel']].mm)
  if 'cone' in changes:changes.setdefault('cone_mm',0.)
  b=replace(b,**changes)
  f=f if hz is None else hz;v=v if volts is None else volts
  assembly.validate(b,f,v)
  if apply:
   apply_design(b,f,v)
   mesh=app.active.mesh
  else:mesh=assembly.Assembly(b)
  return dict(applied=apply,drivers=len(mesh.drives),chamber_l=chambers.volumes(b) if b.layout else [],slicer_settings=profile,parts=getattr(mesh,'printReport',[]),record=assembly.record(b,f,v),nodes=mesh.count,dimensions_mm=b.box().tolist(),tuning_hz=b.test_hz,
              moving_mass_g=mesh.movingMass*1000,linear_spl_1m=float(designs.solve(b,f,v)[0]),rated_w=b.rated_w or None,xmax_power_w=b.xmax_watts)
 @expose('save_design','Save the current validated speaker into Designs. Existing files require overwrite=true.',{'name':label,'overwrite':schema('boolean')},['name'])
 def save(name,overwrite=False):
  path=filename(name)
  if path.exists() and not overwrite:raise ValueError('File exists')
  assembly.save(path,app.active.b,*map(float,app.params[0,:2]))
  return str(path)
 @expose('response','Log-spaced small-signal estimates, separate from nonlinear GPU playback.',dict(start=number(1,20000),stop=number(1,20000),points=count(2,512)))
 def response(start=10,stop=500,points=48):
  if stop<=start:raise ValueError('stop must exceed start')
  f=np.geomspace(start,stop,points)
  return dict(columns=['Hz','dB SPL at 1m','ohm','cone mm','PR mm or duct m/s','box Pa','phase deg','group delay ms'],rows=np.column_stack([f,*designs.response(app.active.b,f,float(app.params[0,1]))]).tolist())
 @expose('drive','Set generator and gravity for subsequent steps. Optionally repair first.',dict(**drive,gravity=number(-100,100),repair=schema('boolean')))
 def generator(hz=None,volts=None,gravity=None,repair=False):
  if hz is not None and hz>app.active.b.max_hz:raise ValueError('Above design frequency range')
  if repair:app.repair_design()
  if hz is not None:app.params[0,0]=hz
  if volts is not None:app.params[0,1]=volts
  if gravity is not None:app.params[3,1]=gravity
  return status()
 @expose('power_test','Reset and arm a tuning-frequency measurement. Fraction 1 uses calculated Xmax power. Step until complete. Any overload can destroy the model.',
         dict(fraction=number(.0001,1.15),watts=number(.0001,1.e6)))
 def power_test(fraction=None,watts=None):
  if watts is not None and fraction is not None:raise ValueError('Choose watts or fraction')
  if watts is not None:fraction=watts/app.active.b.xmax_watts
  if fraction is None:fraction=1.
  app.launch('Power',fraction)
  app.running=False
  return status()
 @expose('cooling_test','Reset and run 100 ms of sine with the current drive at 60x heat. Compare gap_j and temperature_C at the same input.')
 def cooling_test():
  app.launch('Cooling')
  return step(app.coolingTicks)
 @expose('immunity','Set winding and lead protection. Omitted switches are unchanged.',
         {key:schema('boolean') for key in ('wire','heat','pull','former','enamel','leads')})
 def immunity(**switches):
  mask=int(app.params[10,3])
  for i,key in enumerate(('wire','heat','pull','former','enamel','leads')):
   if key in switches:mask=(mask&~(1<<i))|(int(switches[key])<<i)
  app.params[10,3]=mask
  return status()
 @expose('experiment','Reset and arm a real workbench experiment, then call step.',{'key':choice(k for _,k,_ in app.cards)},['key'])
 def experiment(key):
  app.launch(key);app.running=False
  return status()
 @expose('nodes','Inspect a component by part name. Return node IDs, positions in m, velocities in m/s and temperatures in C.',
         dict(part=schema('string'),start=count(0,16383),limit=count(1,512)),['part'])
 def nodes(part,start=0,limit=64):
  ids=app.active.mesh.parts[part][start:start+limit]
  state=np.frombuffer(app.q.read_buffer(app.state),'f').reshape(-1,16)
  return dict(columns=['id','x','y','z','vx','vy','vz','C'],rows=[[i,*state[i,[0,1,2,4,5,6,8]].tolist()] for i in ids])
 @expose('step','Advance Full 3D by 48 kHz ticks. Optional temporary grip offset in mm and heat probe on one physical node.',
         dict(ticks=count(1,48000),node=count(0,16383),dx=number(-1000,1000),dy=number(-1000,1000),dz=number(-1000,1000),grip=number(0,app.MAX_GRIP),heat=schema('boolean')),['ticks'])
 def step(ticks,node=None,dx=0,dy=0,dz=0,grip=0,heat=False):
  if (heat or grip) and node is None:raise ValueError('Pick a node first')
  if node is not None and node>=app.active.mesh.count:raise ValueError('Node out of range')
  old=app.params[[14,15,17]].copy()
  if grip:
   app.params[14,3]=grip;app.params[15]=[*list(app.position(node)+np.array([dx,dy,dz])*.001),node]
  if heat:app.params[17,0]=-node-1
  try:
   for offset in range(0,ticks,96):
    before=app.active.tick
    measuring=app.timeline=='Power'
    app.params[44,1]=float(measuring)
    try:app.aa=app.advance_motion(min(96,ticks-offset))
    finally:app.params[44,1]=0.
    if measuring:
     app.collect_meter(before,True)
     if app.powerRun.done:break
    if not np.isfinite(app.aa).all():raise ValueError('Nonfinite state. Repair before continuing.')
   app.dirty=True
   return status()
  finally:app.params[[14,15,17]]=old;app.running=False
 @expose('microphone','Place the virtual probe or mount a physical mic. Rebuilding the kit resets the session.',
         dict(type=choice(['Virtual',*microphone.profiles]),height=number(.055,1.6),offset=number(-2,2),distance=number(.08,3)),['type'])
 def mic(type,height=.11,offset=0,distance=.25):
  if type!='Virtual' or app.active.mesh.kit:apply_design(app.active.b,*map(float,app.params[0,:2]),None if type=='Virtual' else [type,offset,height,distance])
  app.tape.mic=np.array([offset,height-app.active.mesh.H,distance])
  return status()
 @expose('bake','Record from current state for an even number of milliseconds. Save a .cltake in Captures for GUI replay.',dict(ms=count(2,app.recorder.MAX_MS)),['ms'])
 def bake(ms):
  if ms%2:raise ValueError('Use 2 ms increments')
  tape=app.tape;tape.ms=ms
  app.begin_recording(True)
  if not tape.active:raise ValueError(tape.msg)
  for _ in range(ms//2):app.canvas.draw()
  if tape.active or len(tape.frames)!=ms//2:raise RuntimeError(tape.msg)
  app.running=False;app.dirty=True;app.params[44,1]=0
  level=tape.meter()[1]
  return dict(path=str(tape.export()),spl_db=float(level) if level is not None and math.isfinite(level) else None,frames=len(tape.frames))
 @expose('view','Render the current solver state. Returns a PNG from the application.',dict(camera=choice([v.title for v in views.catalog+views.portraits]+['Mic']),glass=schema('boolean')))
 def view(camera='Box',glass=False):
  if camera=='Mic':app.frame_mic(True)
  else:app.inspect_part(next(v.key for v in views.catalog+views.portraits if v.title==camera))
  app.glassCone=glass;app.dirty=True
  for _ in range(3):app.canvas.draw()
  app.save_photo()
  if app.photoResult!='Saved to Captures':raise ValueError(app.photoTip)
  return Path(app.photoTip)
 return tools

def serve(app,reader,writer):
 tools=install(app)
 for line in reader:
  rid=None
  try:
   req=json.loads(line)
   if not isinstance(req,dict) or req.get('jsonrpc')!='2.0' or not isinstance(req.get('method'),str):raise ValueError('Invalid request')
   if 'id' not in req:continue
   rid=req['id'];method=req['method'];params=req.get('params',{})
   if not isinstance(params,dict):raise ValueError('Invalid params')
   if method=='initialize':
    version=params.get('protocolVersion')
    if version not in ('2024-11-05','2025-03-26','2025-06-18','2025-11-25'):version='2025-11-25'
    result=dict(protocolVersion=version,capabilities=dict(tools={}),serverInfo=dict(name='ThieleSim',version='29.6.0'))
   elif method=='ping':result={}
   elif method=='tools/list':result=dict(tools=[v[0] for v in tools.values()])
   elif method=='tools/call':
    desc,fn=tools[params['name']]
    try:
     kwargs=params.get('arguments',{})
     check(kwargs,desc['inputSchema'],'arguments')
     data=fn(**kwargs)
     if isinstance(data,Path):
      result=dict(content=[dict(type='image',mimeType='image/png',data=base64.b64encode(data.read_bytes()).decode('ascii'))])
     else:result=dict(content=[dict(type='text',text=json.dumps(data,allow_nan=False))])
    except Exception as exc:result=dict(isError=True,content=[dict(type='text',text=str(exc))])
   else:raise NotImplementedError(method)
   answer=dict(result=result)
  except Exception as exc:
   code=-32700 if isinstance(exc,json.JSONDecodeError) else -32601 if isinstance(exc,NotImplementedError) else -32602 if isinstance(exc,KeyError) else -32600
   answer=dict(error=dict(code=code,message=str(exc)))
  writer.write((json.dumps(dict(jsonrpc='2.0',id=rid,**answer))+'\n').encode())
  writer.flush()
