"""Exercise the actual stdio transport and Vulkan state. Optional path to the Windows executable."""
import base64,json,subprocess,sys
from pathlib import Path
cmd=sys.argv[1:] or [sys.executable,'app.py']
with subprocess.Popen([*cmd,'--mcp'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,encoding='utf8') as p:
 def send(method,params,notify=False):
  msg=dict(jsonrpc='2.0',method=method,params=params)
  if not notify:msg['id']=1
  p.stdin.write(json.dumps(msg)+'\n');p.stdin.flush()
  if not notify:
   line=p.stdout.readline()
   assert line,p.poll()
   return json.loads(line)['result']
 assert send('initialize',dict(protocolVersion='2025-11-25',capabilities={},clientInfo=dict(name='test',version='1')))['capabilities']=={'tools':{}}
 send('notifications/initialized',{},True)
 print([t['name'] for t in send('tools/list',{})['tools']],flush=True)
 def call(name,**arguments):
  r=send('tools/call',dict(name=name,arguments=arguments))
  assert not r.get('isError'),r
  c=r['content'][0]
  if c['type']=='image':return base64.b64decode(c['data'])
  return json.loads(c['text'])
 assert call('status')['tick']==0
 assert call('catalog',search='DMA45')['designs']
 assert 'winding' in call('controls')['parts']
 assert send('tools/call',dict(name='design',arguments=dict(changes=dict(fs=0),apply=True)))['isError']
 assert call('design',id=2,changes={'V':2.1,'fs':48},apply=True)['applied']
 assert len(call('response',points=12)['rows'])==12
 assert call('drive',hz=48,volts=1)['design']['fs']==48
 assert call('step',ticks=96)['cone_mm']!=0
 assert call('microphone',type='Vocal')['kit'][0]=='Vocal'
 tip=call('nodes',part='windscreen')['rows'][-1][0]
 print(call('step',node=tip,grip=20000,dz=-100,ticks=192)['cuts'],flush=True)
 png=call('view',camera='Mic')
 assert png.startswith(b'\x89PNG')
 take=call('bake',ms=12)
 assert take['spl_db'] is not None and take['frames']==6 and Path(take['path']).exists()
 print(take,flush=True)
 examples=call('prints')['examples']
 assert len(examples)>=13
 assert call('design',id=examples[0][0],apply=True,changes={'bond':.35})['applied']
 assert call('step',ticks=96)['tick']==96
 audit=call('inspect_print',spacing=2)
 assert audit['parts'] and audit['layer_breaks']==0 and audit['center_clear'],audit
 print(audit,flush=True)
 assert call('immunity',heat=True,former=True)['immunity']==10
 assert call('immunity',heat=False,former=False)['immunity']==0
 call('design',id=5,apply=True)
 assert not call('power_test',fraction=1.)['power_test']['complete']
 result=call('step',ticks=12000)['power_test']
 assert result['held'] and result['thd_pct']>0 and result['mean_w']>=result['target_w'],result
 print(result,flush=True)
 call('design',id=40,changes={'pole_mm':5.5},apply=True)
 call('drive',hz=55,volts=4)
 result=call('cooling_test')
 assert result['tick']==4800 and result['pole_mm']==5.5 and result['gap_j']>0 and result['temperature_C']>20
 print('Vent test',result['gap_j'],result['temperature_C'],flush=True)
 p.stdin.close()
 assert p.wait(timeout=20)==0
print('PASS')
