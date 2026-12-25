"""Run full electromechanics at 115% of predicted Xmax input power."""
from collections import Counter
import argparse,csv,math,sys
import numpy as np
from designs import library
from power import PowerRun,samples
from workmodel import Model,params,q,state,cuts

def check(i,cycles=5,report=None,regulated=True):
 b=library[i]
 hz=b.test_hz
 volts=b.xmax_volts*math.sqrt(1.15)
 m=Model(b);a=m.mesh
 m.attach(hz,volts)
 if b.multiway:params[48,2]=2 # nominal bass power is specified after the crossover
 assert params[44,0]==1
 period=48000/hz
 start=math.ceil(2*period)
 end=start+round(period*cycles)
 energy=0.;rms=0.;pressure=0.
 peak=20.;contact=0.;open_circuit=False;lost=False;fire=False
 control=PowerRun(b,cycles) if regulated else None
 while (not control.done if control else m.tick<end):
  n=min(192,end-m.tick)
  if control:n=control.drive(params)
  elif m.tick<start:
   n=min(n,max(1,round(period/10)),start-m.tick)
   params[0,1]=volts*min(1.,(m.tick+.5*n)/(2*period))
  else:params[0,1]=volts
  v=m.run(n)
  if not np.isfinite(v).all():raise ValueError('nonfinite telemetry')
  if control:control.capture(v,n)
  elif m.tick>start:
   source,current=samples(v,m.tick,n)
   energy+=float(current@source)
   rms+=float(source@source)
  pressure=max(pressure,abs(v[0,2]))
  peak=max(peak,v[6,9],v[1,4],v[2,7]);contact=max(contact,v[2,13])
  if b.multiway:
   peak=max(peak,max(v[335,2:12:4]))
   open_circuit|=bool(v[335,3:12:4].any())
  open_circuit|=bool(v[67,15]);lost|=bool(v[73,4:6].any());fire|=bool(v[73,7])
 flags=np.frombuffer(q.read_buffer(cuts),'u4')
 physical=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:a.count]
 assert np.isfinite(physical).all()
 broken=Counter((a.labels[x],a.labels[y]) for (x,y),key in a.damage.items() if flags[key])
 ok=not (open_circuit or lost or fire or broken) and 0<v[334,5]<.1
 delivered=energy/(end-start)
 actual=math.sqrt(rms/(end-start))
 if control:
  ok=ok and control.passed
  delivered,actual=control.reading()
  volts=float(params[0,1])
 else:assert abs(actual-volts)<.02*volts
 ok=bool(ok and pressure>0 and delivered>0)
 if report:
  report.writerow([i+1,b.name,cycles,round(hz,3),round(b.xmax_watts,5),round(1.15*b.xmax_watts,5),
   round(volts,4),round(actual,4),round(delivered,5),b.xmax,round(float(1000*v[334,5]),4),round(float(peak),2),
   int(open_circuit),int(lost),int(fire),sum(broken.values()),'PASS' if ok else 'FAIL'])
 print('PASS' if ok else 'FAIL',i,b.name,'Hz %.2f V %.3f mm %.3f/%.3f C %.2f N %.2f'%(hz,volts,1000*v[334,5],b.xmax,peak,contact),'open',open_circuit,'mount',lost,'fire',fire,broken.most_common(4),flush=True)
 return ok

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('indices',nargs='*',type=int,help='zero-based library indices')
 parser.add_argument('--fixed-voltage',action='store_true',help='Use the linear predicted voltage without power feedback')
 parser.add_argument('--cycles',type=int,default=5)
 parser.add_argument('--report',type=argparse.FileType('w',encoding='utf8'))
 args=parser.parse_args()
 if args.cycles<1:parser.error('At least one full cycle required')
 report=csv.writer(args.report,lineterminator='\n') if args.report else None
 if report:report.writerow(['Design','Name','Full cycles','Hz','Xmax W calculated','115% W calculated','Set Vrms','Measured Vrms','Measured W primary','Xmax mm','Peak coil mm','Peak C','Open','Mount lost','Fire','Cuts','Result'])
 failed=[]
 for i in args.indices or range(42,len(library)):
  try:
   ok=check(i,args.cycles,report,not args.fixed_voltage)
   if report:args.report.flush()
  except Exception as e:
   import traceback
   traceback.print_exc();print('ERROR',i,ascii(e),flush=True);ok=False
  if not ok:failed.append(i)
 print('Failed',failed)
 sys.exit(bool(failed))
