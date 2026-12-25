"""Load cases for any accepted design. Keys control forces or initial conditions."""
import math
FIRE_RATE=220
def overload_volts(mesh):
 # The coil heats before the rest of the assembly. Scale this fixture
 # by copper heat capacity so a heavy cone does not instantly fuse it.
 copper=mesh.mass[mesh.parts['winding']].sum()
 return min(1000.,math.sqrt(copper*mesh.b.re*1.16e6))
def fire_fixture(mesh,params):
 params[0,:2]=260.,overload_volts(mesh)
 params[9,:2]=1,0;params[11,0]=0;params[43,1:3]=0
 params[44,0]=FIRE_RATE;params[44,2]=4100
def soak_fixture(params):
 params[0,:2]=400.,22.;params[44,0]=100.
cards=[
 ('Sweep','Sweep','Sweep from half to double Fs. 40 ms steps, sine at 4 V RMS.'),
 ('Beat','Beat','8-step beat at Fs, 5 V RMS. Change the active pads on the signal generator.'),
 ('Cannon','Cannon','Fire a 15 g ball at the dust cap. F launches another down the cursor ray.'),
 ('Moon','Moon','Ball in lunar gravity, -1.62 m/s². Left drag the spring handle.'),
 ('Crush cap','Cap','Drive off. Press the apex with a spring-mounted sphere. Withdraw after 25 ms.'),
 ('Rip roll','Rip','20% surround tear strength. Strike the roll with a physical ball.'),
 ('Punch','Punch','Narrow sphere on the diaphragm. 10% cone tensile limit.'),
 ('Coil rub','Rub','Apply 8 N sideways across the winding. Drive at Fs and inspect contact.'),
 ('Chafe','Chafe','Remove 88% of lead insulation. Apply 3 N braid tension, ground basket and drive a square wave.'),
 ('Fire test','Ignite',f'Extreme 260 Hz square, 1.16 MW/kg of winding capped at 1000 V, brake on, {FIRE_RATE}x heat. Keeps immunity settings.'),
 ('Scorch','Scorch','Bare tinsel, grounded chassis, 30 V square wave and 10x thermal time. Pull a lead onto metal to bridge it.'),
 ('Bottom','Bottom','Half Fs at 18 V RMS. Inspect the inward stroke at the back plate.'),
 ('Dent','Dent','Press the cone with a ball. Withdraw and check the remaining crease.'),
 ('Heat soak','Heat','400 Hz sine at 22 V RMS, 100x thermal time. No brake. Watch resistance rise. Reduce voltage to compare.'),
 ('Square','Pulse','80 Hz, 10 V RMS. Inspect voltage, current and back EMF.'),
 ('Zero G','Float','Zero gravity. Release a drifting ball and watch the contact reaction.'),
 ('Glass swap','Glass','Rebuild the active cone with a soda-lime glass shell. Changes the moving mass and fracture limit.'),
 ('Eject','Eject','Weaken the fasteners and apply a 260 N rim load for 16 ms.'),
 ('Crush','Crush','Reduce strut strength to 15% and pull the motor backwards with 170 N for 16 ms.'),
 ('Peel','Peel','6.5% adhesive strength. Off-center probe at the cap joint, followed by withdrawal.'),
 ('Tinsel','Tinsel','Inspect the braided leads. Adjust the lead load or grab the braid.'),
 ('1 kV pulse','Launch','One 48-sample, 1000 V pulse. Real breakage can interrupt the current.'),
 ('Spider','Web','Set weave tear strength to 15%. Pull on an exposed pleat in the spider view.'),
 ('Free spin','Spin','Remove the driver fasteners and start the loose driver spinning in zero gravity. No sustained torque.')]
