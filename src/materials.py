"""SI inputs, effective shell coefficients and component-specific thermal properties."""
from dataclasses import dataclass
import numpy as np
@dataclass(frozen=True)
class Panel:
 name:str
 mm:float
 rho:float
 E:float                 # GPa, effective principal flexural modulus
 cross:float             # transverse / longitudinal
 loss:float              # relative link damping
 yield_strain:float
 tear:float
 cp:float                # J/(kg K)
 conductivity:float      # W/(m K)
 soften:float            # Celsius
 ignition:float          # Celsius, zero disables
 friction:float
 desc:str
 @property
 def sheet(self):return self.mm*.001*self.rho
 @property
 def rigidity(self):return self.E*self.mm**3/12
panels=[
 Panel('Solid walnut / 8 mm',8,640,11.6,.085,1,.008,.045,1500,.14,145,320,.43,'Solid stock. Easier to split between fibers than to pull the fibers apart.'),
 Panel('Raw MDF / 8 mm',8,720,2.7,1,1.15,.007,.027,1500,.14,145,320,.46,'Dense fiberboard. Added panel bending resistance.'),
 Panel('Heavy MDF / 12 mm',12,735,2.5,1,1.26,.008,.03,1500,.14,145,320,.46,'More bending resistance, less air space.'),
 Panel('Birch plywood / 9 mm',9,690,10.2,.56,.96,.011,.049,1600,.15,165,335,.41,'Cross-laminated face and back. Weaker interlaminar bonds can peel.'),
 Panel('Cardboard / B flute',3,172,2.102,.296,1.8,.016,.083,1340,.069,105,247,.58,'Shipping carton. Light, leaky and easy to crease across the flutes.'),
 Panel('Double wall / AB flute',7,132,1.207,.457,1.65,.019,.094,1340,.061,105,247,.55,'Two corrugated cores with a stiffer outer liner.'),
 Panel('Aluminum / 2 mm',2,2700,69,1,.48,.003,.118,900,167,300,0,.32,'Thin brushed sheet. Low damping and persistent dents.'),
 Panel('Styrofoam (EPS) / 15 mm',15,38,.009,.92,2.2,.041,.145,1300,.037,90,365,.62,'Expanded polystyrene. Soft walls crush around the mounts.')]
panels.extend([
 Panel('PLA',3,1240,3.3,.68,1.1,.013,.035,1800,.13,58,370,.35,'Rigid printed polyester. Weak across layers.'),
 Panel('PETG',3,1270,2.1,.77,1.24,.021,.092,1200,.2,78,410,.37,'Ductile printed copolyester.'),
 Panel('ABS',3,1040,1.9,.67,1.16,.019,.074,1450,.17,100,410,.34,'Printed ABS. Layer adhesion depends on chamber heat.')])
# cp, bulk thermal conductivity, onset of softening, ignition, contact friction,
# phase change in Celsius, latent heat divided by cp, node type.
components=[
 (1500,.14,145,320,.43,0,0,'Cabinet'),
 (385,390,530,0,.32,1085,532,'Copper winding'),
 (1180,.18,220,255,.34,0,0,'Former / kraft'),
 (1900,.22,105,375,.35,0,0,'Polypropylene'),
 (490,48,630,0,.34,1490,550,'Pole steel'),
 (900,167,300,0,.32,660,441,'Aluminum frame'),
 (390,125,480,0,.43,1085,525,'Braided lead'),
 (1200,.21,83,405,.38,0,0,'PET cap'),
 (1450,.064,90,345,.71,0,0,'Foam surround'),
 (1320,.18,155,330,.58,0,0,'Resin cloth spider'),
 (900,160,300,0,.32,660,441,'Radiator diaphragm'),
 (1340,.12,140,250,.52,0,0,'Pressed paper'),
 (820,1.05,530,0,.33,0,0,'Glass'),
 (720,4.3,480,0,.46,0,0,'Ferrite'),
 (1250,.24,85,330,.51,0,0,'Flexible adhesive'),
 (1230,.21,135,390,.39,0,0,'Winding enamel')]
def properties(panel):
 rows=np.zeros((len(components)*2,4),'f')
 for j,entry in enumerate(components):
  cp,k,soft,ignite,mu,phase,latent,_=entry
  if j==0:
   cp,k,soft,ignite,mu=panel.cp,panel.conductivity,panel.soften,panel.ignition,panel.friction
   if panel.ignition==0:phase,latent=660,441
  rows[2*j]=cp,k,soft,ignite
  rows[2*j+1]=mu,phase,latent,0
 return rows



@dataclass(frozen=True)
class Fracture:
 # Effective initiation stresses (MPa) and work per cracked area (J/m²).
 # These are tunable calibration estimates, not specimen measurements.
 long:float
 transverse:float
 peel:float
 along_work:float
 split_work:float
 peel_work:float

fracture={
 0:Fracture(72.,4.5,4.,3400.,230.,210.),
 1:Fracture(21.,21.,.82,420.,420.,155.),
 2:Fracture(24.,24.,1.,490.,490.,180.),
 3:Fracture(59.,32.,1.9,1820.,1180.,285.),
 # Estimated equivalent wall strengths, including the voids in the core.
 4:Fracture(9.,4.,.23,430.,205.,62.),
 5:Fracture(8.,4.6,.29,525.,290.,89.),
 7:Fracture(.36,.33,.25,125.,110.,80.)}

def cohesive(panel,cos2,interlayer,span):
 # Interpolate reciprocal strength (a Hankinson-type directional law).
 # Use a two-layer equivalent laminate. The core is a separate interface.
 mat=panels[panel];law=fracture[panel]
 if interlayer:
  strength=law.peel;work=law.peel_work
  modulus=min(.62,mat.E*mat.cross*.65)
 else:
  strength=1./(cos2/law.long+(1.-cos2)/law.transverse)
  work=law.split_work+cos2*(law.along_work-law.split_work)
  modulus=mat.E*(mat.cross+(1.-mat.cross)*cos2)
 # For a bilinear traction-opening law the enclosed triangle has area G.
 onset=span*strength/(1000.*modulus)
 end=max(1.2*onset,2.*work/(strength*1.e6))
 return modulus,onset,end

# Serialized material IDs stay in this order in design records.
cone_names=['Polypropylene','Pressed paper','Glass','Aluminum']
cone_components=(3,11,12,5)
