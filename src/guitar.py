"""Single-driver guitar combos. Cabinet envelopes in mm, rated amplifier output in watts."""
from typing import NamedTuple
import math

class Combo(NamedTuple):
 name:str
 speaker:str
 inches:float
 watts:int
 ohms:int
 width:int
 height:int
 depth:int
 rear:float  # fraction of baffle area open at rear, estimated
 finish:int
 voice:int
 fs:float
 url:str

def combo(name,speaker,size,power,z,w,h,d,rear,finish,voice,fs,slug):
 base={'Fender':'https://www.fender.com/products/','Vox':'https://voxamps.com/product/',
       'Marshall':'https://www.marshall.com/us/en/product/','Orange':'https://orangeamps.com/products/',
       'Boss':'https://www.boss.info/global/products/'}
 return Combo(name,speaker,size,power,z,w,h,d,rear,finish,voice,fs,base[name.split()[0]]+slug)

# Finish: silver, tweed, diamond, gold, citrus, charcoal.
# Voice: American, British bright, lead, dark crunch, solid state, modelling.
models=(
 combo("Fender '57 Custom Champ","Weber Special Design",8,5,4,343,318,191,.39,2,0,105,'57-custom-champ'),
 combo("Fender '65 Princeton Reverb","Jensen C10R",10,12,8,505,406,241,.36,1,0,96.6,'65-princeton-reverb'),
 combo("Fender '65 Deluxe Reverb","Jensen C12K",12,22,8,622,445,241,.39,1,0,115,'65-deluxe-reverb'),
 combo('Fender Pro Junior IV','Jensen P10R',10,15,8,387,368,222,.37,2,0,97,'pro-junior-iv'),
 combo('Fender Blues Junior IV','Celestion A-Type',12,15,8,457,406,233,.32,1,0,75,'blues-junior-iv'),
 combo('Fender Hot Rod Deluxe IV','Celestion A-Type',12,40,8,597,476,267,.42,1,0,75,'hot-rod-deluxe-iv'),
 combo('Vox AC4C1-12','Celestion VX12',12,4,16,406,451,211,0,3,1,85,'ac-4-custom/'),
 combo('Vox AC10C1','Celestion VX10',10,10,16,520,410,210,0,3,1,95,'ac10-custom/'),
 combo('Vox AC15C1','Celestion G12M Greenback',12,15,16,602,456,265,.28,3,1,75,'ac15-custom/'),
 combo('Vox AC30S1','Celestion VX12',12,30,16,658,550,265,.34,3,1,85,'ac30s1/'),
 combo('Marshall DSL1CR','Celestion Eight-15',8,1,16,360,340,215,.35,4,2,100,'dsl1-combo'),
 combo('Marshall DSL5CR','Celestion Ten-30',10,5,16,455,420,240,.34,4,2,93,'dsl5-combo'),
 combo('Marshall DSL20CR','Celestion Seventy 80',12,20,16,500,420,250,.36,4,2,85,'dsl20-combo'),
 combo('Marshall DSL40CR','Celestion V-Type',12,40,16,620,490,252,.39,4,2,75,'dsl40-combo'),
 combo('Orange Crush 12','Voice of the World',6,12,4,305,290,175,0,5,4,128,'crush-12'),
 combo('Orange Crush 20','Voice of the World',8,20,4,375,325,197,0,5,4,110,'crush-20'),
 combo('Orange Crush 35RT','Voice of the World',10,35,4,440,400,230,0,5,4,97,'crush-35rt'),
 combo('Orange Rocker 15','Celestion G10N-40',10,15,16,470,410,260,.33,5,3,98,'rocker-15-combo'),
 combo('Boss Katana-50 Gen 3','Custom 12',12,50,4,470,398,238,.38,6,5,82,'katana-50_gen_3/'),
 combo('Boss Katana-100 Gen 3','Custom 12',12,100,8,530,484,248,.38,6,5,78,'katana-100_gen_3/'))
by_driver={}

def extend(Design,library,data,names,sizes,families):
 for m in models:
  i=len(data)
  by_driver[i]=m
  families[m.name]='guitar'
  od,sd,vas,le,xmax={6:(156,125,5,.32,1.2),8:(207,213,12,.37,1.2),
                      10:(259,330,24,.48,1.),12:(307,491,43,.6,1.25)}[m.inches]
  qm,qe,re=6.2,.94,.82*m.ohms
  # Jensen 8 ohm sheets 14 and 15. Other motor constants are estimates.
  if m.speaker=='Jensen C10R':qm,qe,vas,sd,re,le,xmax=9.,1.76,23.8,330.1,6.7,.53,.8
  if m.speaker=='Jensen C12K':qm,qe,vas,sd,re,le,xmax=16.4,.86,19.6,490.9,6.75,.84,1.
  names.append(m.name);sizes.append(m.inches)
  data.append([m.name,m.fs,qm,qe,qm*qe/(qm+qe),vas,sd,re,le,xmax,m.url])
  wall=12 if m.inches<=8 else 15
  volume=(m.width-2*wall)*(m.height-2*wall)*(m.depth-2*wall)*1e-6-.058*od**3/1e6
  library.append(Design(i,0,volume,0.,0.,0.,od,wall,m.fs,qm,qe,vas,sd,re,le,xmax,
                        roll=3,cone=1,holes=4,panel=1 if m.voice>=4 else 3,cone_mm=.033*m.inches))

def settings(m):
 # Low and high crossover frequencies, mid response, drive, supply compression.
 low,high,mid,drive,sag=((220,2200,.58,1.2,.15),(290,1950,.94,1.5,.19),
                        (155,1700,1.18,2.1,.12),(185,1250,1.24,2.,.16),
                        (200,1500,1.1,1.65,0.),(180,2100,.88,1.1,.02))[m.voice]
 coeff=lambda hz:1-math.exp(-math.tau*hz/48000)
 return [[math.sqrt(2*m.watts*m.ohms),drive,1.,1.],
         [coeff(low),coeff(high),mid,sag]]
