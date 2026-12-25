"""Driver parameters from each linked sheet. Cabinets are original estimates."""
import math
from dataclasses import replace

# Model, nominal inches, frame mm, Fs, Qms, Qes, Vas L, Sd cm², Re, Le mH, Xmax mm,
# wall mm, closed L, vented L, target Hz, vent diameter mm, data sheet.
drivers=[
 ('DMA58-4',2,58,165.5,2.4,.56,.149,14.5,3.6,.2,2,5,.22,.49,141,12,'https://www.daytonaudio.com/images/resources/295-582--dayton-audio-dma58-4-specification-sheet.pdf'),
 ('DMA70-4',2.5,70,113,2.04,.56,.524,22.9,4,.3,2,6,.48,1.15,100,16,'https://www.daytonaudio.com/images/resources/295-584--dayton-audio-dma70-4-specification-sheet.pdf'),
 ('ND90-4',3.5,93,90.2,5.1,.72,1.06,31.2,3.6,.62,4,8,1.4,2.65,78,23,'https://www.daytonaudio.com/images/resources/ND90-4%203-1_2_%20Aluminum%20Cone%20Full-Range%20Driver%204%20Ohm%20Specification%20Sheet.pdf'),
 ('ND105-4',4,105,78.7,7.42,.66,1.97,51.5,3.7,.76,4,9,2.1,4.8,69,27,'https://www.daytonaudio.com/images/resources/290-212-dayton-audio-nd105-4-specifications.pdf'),
 ('RS125-4',5,125.5,57.2,2.04,.45,5.29,52.8,2.9,.28,4,11,2.6,7.2,54,32,'https://www.daytonaudio.com/images/resources/295-370-dayton-audio-rs125-4-spec-sheet-revised.pdf'),
 ('SIG150-4',5.25,152,61.5,5.78,.53,8.7,96,3.7,.35,4,12,5.2,12.6,56,42,'https://www.daytonaudio.com/images/resources/295-652--dayton-audio-sig150-4-spec-sheet.pdf'),
 ('RS150-4',6,150,45.1,1.96,.4,16.4,85,3.1,.34,4.4,13,6,18,45,43,'https://www.daytonaudio.com/images/resources/295-372-dayton-audio-rs150-4-spec-sheet-revised.pdf'),
 ('RS180-4',7,180.5,38.4,2.13,.59,21.2,124.7,3.1,.45,6,15,14,32,36,53,'https://www.daytonaudio.com/images/resources/295-374--dayton-audio-rs180-4-spec-sheet.pdf'),
 ('RS225-4',8,225,33,2.02,.52,46.4,213.8,3.2,.49,6,18,25,56,31,66,'https://www.daytonaudio.com/images/resources/295-376-dayton-audio-rs225-4-spec-sheet-revised.pdf'),
 ('RSS460HO-4',18,461.5,18.8,4.05,.35,272,1164,3.2,2.24,12.75,25,138,285,20,122,'https://daytonaudio.com/product/1098/rss460ho-4-18-reference-ho-subwoofer-4-ohm'),
]

# Cabinet sizes and tunings are proposed alignments, not factory presets.
pa=[
 ('Alpha-6A',6,167.4,103,5.68,.6,5.8,126.7,7.2,.19,3.5,12,6,12,91,45,'https://eminence.com/products/alpha_6a'),
 ('Beta-10A',10,256.8,53,8.14,.52,60.1,344.9,5.75,.67,3,15,24,56,54,76,'https://eminence.com/products/beta_10a'),
 ('Delta-12A',12,305.6,55,5.27,.46,81.3,519.5,6.3,.74,2.4,18,38,68,52,94,'https://eminence.com/products/delta_12a'),
 ('Kappa-15A',15,385.1,33,8.9,.33,321.3,856.3,5.22,1.05,4,18,90,156,39,115,'https://eminence.com/products/kappa_15a'),
 ('8FE200',8,209.2,80,13,.66,16.1,209,5.9,.44,4.67,15,11,22,75,64,'https://faitalpro.com/en/products/LF_Loudspeakers/product_details/index.php?id=401030100'),
 ('12PR320',12,316,42,7.8,.39,113.3,539,5.3,.67,7.37,18,39,80,47,107,'https://faitalpro.com/en/products/LF_Loudspeakers/product_details/index.php?id=101050135'),
 ('15PR400',15,393,35,6,.34,248.9,857,5.1,.72,5.75,21,85,149,41,126,'https://faitalpro.com/en/products/LF_Loudspeakers/product_details/?id=101060100')]
# Generic miniature drivers. Estimated parameters throughout.
mini=[
 ('Pocket AM',2,51,224,3.2,1.1,.082,12,7.2,.08,.55,3,.114,'radio'),
 ('Clock radio',2.5,65,186,3.6,1.2,.22,20,7.1,.11,.7,4,.24,'radio'),
 ('Table radio',3.5,89,144,4.1,1.08,.76,39,6.9,.15,.9,5,.55,'radio'),
 ('Travel phones',1.25,32,112,3.2,.73,.43,4.6,30,.055,.35,2,.029,'phones'),
 ('Studio phones',1.57,40,90,3.8,.64,1.3,8,32,.09,.52,2,.052,'phones'),
 ('Bass phones',1.97,50,75,4,.55,2.2,12,28,.12,.7,3,.091,'phones')]
families={row[0]:'hifi' for row in drivers}
families.update({row[0]:'pa' for row in pa})
families.update({row[0]:row[-1] for row in mini})
rolls=['Foam','Rubber','Pleated cloth','Pleated paper','Film']

def ported(b,kind,litres,hz,bore):
 width,gap=(bore,0.) if kind==1 else (round(bore*2.35,1),round(bore*.31,1))
 area=(math.pi*width**2/4 if kind==1 else width*gap)*1e-6
 duct=1000*(area/(.001*litres*(math.tau*hz/343)**2)-1.46*math.sqrt(area/math.pi))
 return replace(b,kind=kind,V=litres,w=width,gap=gap,length=round(duct,1))

def extend(Design,library,data,names,sizes):
 for model,size,od,fs,qm,qe,vas,sd,re,le,xmax,wall,closed,litres,hz,bore,url in drivers:
  i=len(data)
  data.append([model,fs,qm,qe,qm*qe/(qm+qe),vas,sd,re,le,xmax,url])
  sizes.append(size);names.append(model)
  b=Design(i,0,closed,0.,0.,0.,od,wall,fs,qm,qe,vas,sd,re,le,xmax,cone=3,roll=1)
  compact=replace(b,V=round(max(.82*closed,.15),3))
  cap=round(1.e6/(math.tau*re*compact.test_hz))
  # Short full-range units use a higher slot alignment.
  slotV,slotHz=(1.4,110.) if model=='DMA70-4' else (round(litres*1.17,3),hz*.92)
  library.extend([b,replace(compact,capacitor=cap),
    ported(b,1,litres,hz,bore),ported(b,2,slotV,slotHz,bore),
    replace(b,kind=1,w=round(bore*1.20,1),length=wall*3,resistance=320,V=round(1.23*closed,3))])

 for model,size,od,fs,qm,qe,vas,sd,re,le,xmax,wall,closed,litres,hz,bore,url in pa:
  i=len(data)
  data.append([model,fs,qm,qe,qm*qe/(qm+qe),vas,sd,re,le,xmax,url])
  names.append('PA '+model);sizes.append(size)
  b=Design(i,0,closed,0.,0.,0.,od,wall,fs,qm,qe,vas,sd,re,le,xmax,panel=3,roll=2,braced=1)
  library.extend([b,ported(b,2,litres,hz,bore)])
 for model,size,od,fs,qm,qe,vas,sd,re,le,xmax,wall,closed,family in mini:
  i=len(data)
  data.append([model,fs,qm,qe,qm*qe/(qm+qe),vas,sd,re,le,xmax,''])
  names.append(model);sizes.append(size)
  phone=family=='phones'
  library.append(Design(i,0,closed,0.,0.,0.,od,wall,fs,qm,qe,vas,sd,re,le,xmax,cone=int(not phone),roll=4 if phone else 3))

 # Throat and coil dimensions from the ASD 1001. Unpublished T/S,
 # diaphragm excursion and the Phantom motor are engineering estimates.
 for family,model,size,od,fs,qm,qe,vas,sd,re,le,xmax,wall,litres,url in (
  ('horn','ASD 1001 study',1.3,52,590,3.1,.43,.012,8.55,6.7,.055,.13,4,.047,'https://eminence.com/products/asd_1001'),
  ('opposed','Phantom I 108 study',6.5,170,38,4.,.48,11.,142.,3.4,.49,12.,6,6.,'https://www.devialet.com/en-eu/legacy/phantom-i/phantom-i-108db-dark-chrome-stereo/')):
  i=len(data);families[model]=family
  data.append([model,fs,qm,qe,qm*qe/(qm+qe),vas,sd,re,le,xmax,url])
  names.append(model);sizes.append(size)
  library.append(Design(i,0,litres,0.,0.,0.,od,wall,fs,qm,qe,vas,sd,re,le,xmax,cone=3,cone_mm=.325 if family=='opposed' else 0.,roll=4 if family=='horn' else 1,finish=0 if family=='opposed' else 1))
