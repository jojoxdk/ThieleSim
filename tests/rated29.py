"""Run at the calculated Xmax-limited input power. No audio filtering."""
from workmodel import *
from designs import library
from power import PowerRun
import recorder,sys,csv

def measure(i,mode="xmax"):
 b=library[i]
 m=Model(b);m.attach(b.test_hz,0)
 if b.multiway:params[48,2]=2
 target=b.xmax_watts
 if mode!='xmax':
  if not b.rated_w:raise ValueError('No published driver rating')
  target=b.rated_w if mode=='rated' else min(target,b.rated_w)
 test=PowerRun(b,fraction=target/b.xmax_watts)
 params[44,1]=1

 while not test.done:
  ticks=test.drive(params,96)
  v=m.run(ticks)
  test.observe(np.frombuffer(q.read_buffer(grid,126000*4,ticks*48*4),'i4').reshape(-1,48),m.mesh)
  q.write_buffer(grid,126000*4,bytes(ticks*48*4))
  test.capture(v,ticks)
 params[44,1]=0
 test.analyze(m.mesh)
 thd,residual=test.spectrum or (math.nan,math.nan)
 watts,volts=test.reading()
 return [i,b.name,round(test.hz,3),round(test.target,4),round(float(watts),4),round(float(volts),4),round(float(v[334,5]*1000),3),
         b.xmax,round(float(v[1,4]),2),int(v[73,2]),int(v[67,15]),int(sum(v[73,4:6])),round(float(thd),3),round(float(residual),3),test.time,bool(test.passed)]
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--mode',choices=['xmax','rated','lower'],default='xmax')
 parser.add_argument('indices',type=int,nargs='*')
 args=parser.parse_args()
 out=csv.writer(sys.stdout)
 out.writerow('id,name,Hz,target_W,mean_W,Vrms,peak_mm,Xmax_mm,coil_C,cuts,open,lost,THD2_5_pct,residual_pct,ticks,held'.split(','))
 for i in args.indices or range(len(library)):
  if args.mode!='xmax' and not library[i].rated_w:continue
  try:out.writerow(measure(i,args.mode))
  except Exception as exc:out.writerow([i,library[i].name,'ERROR',str(exc)])
  sys.stdout.flush()
