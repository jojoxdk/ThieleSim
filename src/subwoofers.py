"""Manufacturer-based starting points. Unknown motor and cabinet details are estimates."""
import math

def extend(Design,library,data,names,sizes):
 def entry(model,size,diameter,fs,qm,qe,vas,sd,re,le,xmax,volume,wall,source,**edition):
  data.append([model,fs,qm,qe,qm*qe/(qm+qe),vas,sd,re,le,xmax,source])
  names.append(model);sizes.append(size)
  width=edition.pop('w',0.)
  length=edition.pop('length',0.)
  library.append(Design(len(data)-1,int(width>0),volume,width,0.,length,diameter,wall,fs,qm,qe,vas,sd,re,le,xmax,finish=2,**edition))

 # Sealed volumes in the manuals, plus the Inhuman's 7 ft³, smaller straight vent for clearance.
 area=.036
 length=1000*(area/(.198218*(math.tau*32/343)**2)-1.46*math.sqrt(area/math.pi))
 entry('Sundown Inhuman 18',18,473,23.9,3.601,.208,55.58,1641.9,1.78,4.253,41,198.218,25,
       'https://sundownaudio.com/products/inhuman',w=2000*math.sqrt(area/math.pi),length=length,trim=4,depth_mm=396,cone_mm=.95)
 entry('JL Audio 12W7AE-3',12,318,27.2,7.807,.514,66,542,2.47,1.55,29,38.94,19,
       'https://static.garmin.com/pumac/W7AE_MAN.pdf',trim=5,depth_mm=241,roll=1,cone=0)
 entry('MTX JackHammer T9922-22',22,562,24,5.044,.441,163.56,1728,.87,2.6,25.4,230.,26,
       'https://www.mtx.com/MTX002140D-T9922-22-Owners-Manual.pdf',trim=6,depth_mm=535,roll=1)
 entry('MTX JackHammer TS9924-22',24,610,20,5.95,.421,520.21,3122,1.,2.8,34.29,288.83,26,
       "https://www.mtx.com/vcf/3284/MTX003284-TS9924-22-Owner%27s-Manual.pdf",trim=6,depth_mm=610,roll=1,sides=4)
 # Manufacturer quotes swept litres over both strokes, not an Sd or T/S table.
 for size,diameter,depth,litres,box,fs,vas in [(64,1500,596,105.13,3200.,12.,4800.),(100,2360,775,277.93,9500.,9.,14500.)]:
  entry(f'ASCENDO THE{size} study',size,diameter,fs,6.,.39,vas,10*litres/.078,1.68,4.2,39.,box,50.,
        f'https://www.ascendo-immersive-audio.com/products/the{size}-sub-pro-passive-sealed',trim=7,depth_mm=depth,roll=1,cone_mm=2.1)
 for size,outer,d,fs,qm,qe,vas,le,xmax,litres in [(10,276,217,32.,6.62,.48,33.,1.1,7.9,20.),(12,328,250,26.4,5.86,.44,55.5,1.2,7.5,28.)]:
  entry(f'Sony Xplod XS-L{size}1P5',size,outer,fs,qm,qe,vas,math.pi*(d/20)**2,3.2,le,xmax,litres,18.,
        f'https://www.sony.co.uk/electronics/support/car-marine-entertainment-in-car-speakers/xs-l{size}1p5/specifications',trim=8,sides=5,roll=1,cone=0)
