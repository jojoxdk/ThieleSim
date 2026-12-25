// Implicit spring with shared total stiffness and force budget for a brush.
// Limit the velocity impulse on very light nodes to protect the contact solver.
fn handleForce(error:vec3f, velocity:vec3f, inverseMass:f32, grip:f32, share:f32)->vec3f{
 if(share<=0.||inverseMass<=0.){return vec3f(0);}
 let k=grip*share;
 let damping=1.6*sqrt(k/inverseMass);
 let delta=1./48000.;
 let pull=(k*error-damping*velocity)/(1.+delta*inverseMass*(damping+delta*k));
 // Limit the change in speed per tick, with more headroom for a
 // stiff grip. A fixed 60 m/s ceiling stalled light paper at 1-3 N.
 let dvLimit=60.+420.*smoothstep(10000.,1000000.,grip);
 let budget=min(10000.*share,dvLimit/(delta*inverseMass));
 return pull*min(1.,budget/max(1e-8,length(pull)));
}
// Local heat exchange with a hot tool. Uses the existing material ignition law.
fn tipRate(point:vec3f,center:vec3f,radius:f32,temp:f32,step:f32)->f32{
 let t=max(0.,1.-distance(point,center)/radius);
 return t*t*max(0.,1450.-temp)*min(640.,.75/max(1e-9,step));
}

// Return mapping for fiber stretch and transverse bending. Accumulated
// plastic work survives even if a fold is subsequently pushed flat.
fn creaseUpdate(reference:vec3f,offset:vec3f,previous:vec3f,work:f32,yieldStrain:f32)->vec4f{
 let span=max(length(reference),1.e-8);
 let axis=reference/span;
 let deflection=offset-previous;
 let extension=axis*dot(deflection,axis);
 let flex=deflection-extension;
 let load=length(flex+.62*extension)/span;
 let threshold=yieldStrain*(1.-.78*work);
 let advance=.12*max(0.,load-threshold)/max(load,1e-9);
 let shift=advance*deflection;
 return vec4f(previous+shift,min(1.,work+length(shift)/(span*.24)));
}

// Exchange watts with a triangle hit by the wire's perpendicular projection.
// Effective conductance includes a resistive enamel layer. Radiative exchange
// remains across a small gap. Both terms vanish outside the local search.
fn wireHeat(cu:f32,fiber:f32,dist:f32,radius:f32,enamelLoss:f32,cap:f32,step:f32)->f32{
 // Distance is measured to the paper midsurface. Include half its
 // gauge in contact and the exposed footprint of this lumped wire sample.
 let gap=max(0.,dist-radius-.00006);
 let contact=1.-smoothstep(.000045,.00019,gap);
 let conduct=.0048*clamp(pow(radius/.0002,2.),.45,36.)*(.56+.44*enamelLoss)*contact;
 let area=6.*radius*radius;
 let t1=cu+273.15;let t2=fiber+273.15;
 let view=1./(1.+gap*gap/(4.*radius*radius));
 let radiation=5.6703744e-8*.68*area*view*(t1+t2)*(t1*t1+t2*t2);
 let g=min(conduct+radiation,.072*cap/max(step,1e-8));
 return g*(cu-fiber);
}
fn exchangeHeat(base:u32,wire:u32,face:vec3u,bary:vec3f,power:f32){
 // Exactly equal and opposite integer transfers including rounding.
 var total=0i;
 for(var z=0u;z<3u;z++){
  let transfer=i32(round(power*max(0.,bary[z])*1e5));
  atomicAdd(&grid[base+face[z]],bitcast<u32>(transfer));
  total+=transfer;
 }
 atomicSub(&grid[base+wire],bitcast<u32>(total));
}

// Effective local reluctance increases when the ceramic separates from a
// pole plate. The finite transition avoids a discontinuity at first fracture.
fn magnetCoupling(front:f32,back:f32,radius:f32)->f32{
 let gap=max(0.,front-.031*radius)+max(0.,back-.031*radius);
 let normalized=gap/max(.0001,.052*radius);
 return 1./(1.+normalized*normalized);
}

// Both builders recover rotation from the surviving material neighborhood.
fn cof(a:mat3x3f)->mat3x3f{
 return mat3x3f(cross(a[1],a[2]),cross(a[2],a[0]),cross(a[0],a[1]));
}
fn outer(a:vec3f,b:vec3f)->mat3x3f{return mat3x3f(a*b.x,a*b.y,a*b.z);}
fn polarBasis(covariance:mat3x3f)->mat3x3f{
 var m=covariance;
 for(var k=0;k<5;k++){
  let b=cof(m)*(1./determinant(m));
  let g=sqrt(length(vec3f(length(b[0]),length(b[1]),length(b[2])))/max(1e-8,length(vec3f(length(m[0]),length(m[1]),length(m[2])))));
  m=m*(g*.5)+b*(.5/g);
 }
 return m;
}
const identity3=mat3x3f(vec3f(1,0,0),vec3f(0,1,0),vec3f(0,0,1));

// Common fuel law. Absolute Celsius, remaining dry mass fraction, oxygen
// relative to room air. The return value is fuel fraction per second.
fn burnRate(t:f32,flash:f32,consumed:f32,previous:f32,oxygen:f32,step:f32)->f32{
 if(flash<=0.||consumed>=1.||oxygen<.045){return 0.;}
 let sustain=select(0.,62.,previous>.0001);
 let ignite=smoothstep(flash-34.,flash+14.,t+sustain);
 let rate=ignite*oxygen*(.28+min(2.4,max(0.,t-20.)*.0022));
 return min(rate,(1.-consumed)/max(step,1e-9));
}
// Heat flow through the adhesive footprint. Limit the conductance for
// accelerated time and multiple wire samples feeding one paper node.
fn gluePower(deltaT:f32,area:f32,capacityMin:f32,dtHeat:f32)->f32{
 let g=min(area*.19/.000045,.045*capacityMin/max(dtHeat,1.e-9));
 return g*deltaT;
}

// Approximate exposure of a neighboring surface to burning fibers. The
// plume follows gravity. Radiation can heat nearby material on either side.
fn flameExposure(delta:vec3f,gravity:vec3f,burning:f32,t:f32,scale:f32)->f32{
 if(burning<=0.){return 0.;}
 let up=-gravity/max(1.e-5,length(gravity));
 let x=delta/max(.2,scale);
 let height=dot(x,up);let d2=dot(x,x);
 let crossSection=max(0.,d2-height*height);
 let plume=smoothstep(-.007,.009,height)*(1.-smoothstep(.025,.065,height))*length(up)*exp(-crossSection/.00016);
 let radiation=.87/(1.+d2/.00024);
 return min(1.,burning/105.)*(radiation+1.13*plume)*max(0.,815.-t);
}
fn adjacentFlame(distanceMeters:f32,pitch:f32,activity:f32,t:f32)->f32{
 let radius=clamp(.9*pitch,.008,.024);
 let view=1./(1.+distanceMeters*distanceMeters/(radius*radius));
 return activity*view*max(0.,860.-t)*1.25;
}

// Keep extrema at solver rate, independently of rendering cadence.
// xy accumulates the current period. zw holds the last complete period.
fn strokeEnvelope(old:vec4f,x:f32,phase:f32,previous:f32)->vec4f{
 let next=vec2f(min(old.x,x),max(old.y,x));
 return select(vec4f(next,old.zw),vec4f(x,x,old.xy),phase<previous);
}

// Shared scratch above the complete per-link plasticity region [0,480000).
// Tighter cells on the separate swept strand index. Increase the
// pathological-box guard in proportion so the usable span never shrinks.
fn sweepCell()->f32{return u.p[40].x*.66;}
fn indexStrand(i:u32,x:vec3f,size:f32){
  // Hash starting positions. The maximum sweep expands the face query.
  let slot=494000u+hash(vec3i(floor(x/size)));
  let old=atomicExchange(&grid[slot],i+1u);
  atomicStore(&grid[514000u+i],old);

  for(var k=0u;k<3u;k++){
   atomicMax(&grid[493991u+2u*k],bitcast<u32>(max(0.,x[k]+10.)));
   atomicMax(&grid[493992u+2u*k],bitcast<u32>(max(0.,10.-x[k])));
  }
 }

fn finishStrand(i:u32)->State{
 var finalState=tmp[i];
  for(var k=0u;k<3u;k++){
   let impulse=f32(bitcast<i32>(atomicExchange(&grid[540000u+3u*i+k],0u)))*1.e-10;
   let change=impulse*nodes[i].r.w;
   finalState.v[k]+=change;finalState.p[k]+=dt*change;
  }

 return finalState;
}
fn clearStrands(i:u32){
 atomicStore(&grid[494000u+i],0u);
 if(i<7u){atomicStore(&grid[493990u+i],0u);}
}
// Conservative bounds on the current copper positions, expanded by
// each caller for surface reach and (for swept contact) predicted travel.
fn nearStrand(low:vec3f,high:vec3f)->bool{
 for(var k=0u;k<3u;k++){
  if(low[k]>bitcast<f32>(atomicLoad(&grid[493991u+2u*k]))-9.99999||
     high[k]<9.99999-bitcast<f32>(atomicLoad(&grid[493992u+2u*k]))){return false;}
 }
 return true;
}
fn traceStrands(f:vec3u,skin:f32,size:f32,maxRadius:f32,lane:u32){
 let a=s[f.x].p.xyz;let b=s[f.y].p.xyz;let c=s[f.z].p.xyz;
 let d=tmp[f.x].p.xyz;let e=tmp[f.y].p.xyz;let h=tmp[f.z].p.xyz;
 let sweep=bitcast<f32>(atomicLoad(&grid[493990]));
 let reach=skin+maxRadius+sweep;
 let low=min(min(a,b),min(c,min(d,min(e,h))))-reach;
 let high=max(max(a,b),max(c,max(d,max(e,h))))+reach;
 if(!nearStrand(low,high)){return;}
 let lo=vec3i(floor(low/size));let dims=vec3i(floor(high/size))-lo+1;
 if(any(dims>vec3i(64))){return;}
 let n0=cross(b-a,c-a);let n1=cross(e-d,h-d);
 if(min(length(n0),length(n1))<1.e-11){return;}
 let normal=normalize(n0);let after=normalize(n1);
 for(var code=i32(lane);code<dims.x*dims.y*dims.z;code+=8){
  let key=lo+vec3i(code%dims.x,(code/dims.x)%dims.y,code/(dims.x*dims.y));
  var next=atomicLoad(&grid[494000u+hash(key)]);
  while(next>0u){
   let i=next-1u;next=atomicLoad(&grid[514000u+i]);
   let p=s[i].p.xyz;let q=tmp[i].p.xyz;
   if(any(vec3i(floor(p/size))!=key)){continue;}
   let side=select(-1.,1.,dot(p-a,normal)>=0.);
   let before=abs(dot(p-a,normal));let end=side*dot(q-d,after);
   let radius=skin+strandRadius(i);
   if(end>=radius){continue;}
   let t=clamp((before-radius)/max(1.e-10,before-end),0.,1.);
   let origin=mix(a,d,t);let u0=mix(b,e,t)-origin;let v0=mix(c,h,t)-origin;
   let loc=mix(p,q,t)-origin;let area=cross(u0,v0);
   let invArea=area/max(1.e-23,dot(area,area));
   let y=dot(cross(loc,v0),invArea);let z=dot(cross(u0,loc),invArea);
   let w=vec3f(1.-y-z,y,z);
   if(any(w<vec3f(-.00001))){continue;}
   if(embeddedStrand(i,f,w,radius)){continue;}
   let mass=1./(nodes[i].r.w+dot(w*w,vec3f(nodes[f.x].r.w,nodes[f.y].r.w,nodes[f.z].r.w)));
   let n=side*after;
   let rel=tmp[i].v.xyz-w.x*tmp[f.x].v.xyz-w.y*tmp[f.y].v.xyz-w.z*tmp[f.z].v.xyz;
   let slip=rel-n*dot(rel,n);
   // A rotating or inverting facet can sweep its infinite plane across
     // a distant turn. Only the velocity of the finite contact patch can
     // supply a normal impact. Correct residual overlap over several ticks.
     let closing=max(0.,-dot(rel,n));
     let depth=max(0.,radius-length(q-w.x*d-w.y*e-w.z*h));
     let push=min(max(0.,radius-end-.8*max(0.,radius-before))/dt,closing+.18*depth/dt);
   let impulse=mass*(n*push-slip*min(1.,.35*push/max(1.e-9,length(slip))));
   for(var k=0u;k<3u;k++){
    var sum=0i;
    for(var l=0u;l<3u;l++){
     let piece=i32(round(clamp(impulse[k]*w[l]*1.e10,-4.e8,4.e8)));
     atomicSub(&grid[540000u+3u*f[l]+k],bitcast<u32>(piece));
     sum+=piece;
    }
    atomicAdd(&grid[540000u+3u*i+k],bitcast<u32>(sum));
   }
   if(push>0.){countWireHit();}
  }
 }
}

// A curved shell bends elastically until the outside fibers yield.
// The angle is measured relative to the co-rotating rest chord.
fn shellCrease(rest:vec3f,delta:vec3f,old:vec3f,work:f32,halfGauge:f32,yieldStrain:f32)->vec4f{
 let r=rest+old;let p=rest+delta;
 let span=max(1.e-7,length(r));
 let axial=abs(length(p)-span)/span;
 let turn=length(p/max(length(p),1.e-7)-r/span);
 let bend=halfGauge*turn/span;
 let load=axial+bend;
 let excess=max(0.,load-yieldStrain*(1.-.78*work));
 let shift=(delta-old)*(.12*excess/max(load,1.e-9));
 return vec4f(old+shift,min(1.,work+length(shift)/(.24*span)));
}

// A spiral-wound former yields by local ply slip. Separate changes of
// radius of curvature from membrane extension, so a hinge does not
// shorten the tube on every reversal. All lengths are in metres.
fn plyCrease(rest:vec3f,delta:vec3f,old:vec3f,work:f32,halfGauge:f32,yieldStrain:f32)->vec4f{
 let r=rest+old;let p=rest+delta;
 let span=max(1.e-7,length(r));let stretched=max(1.e-7,length(p));
 let n=r/span;let m=p/stretched;
 let bend=halfGauge*length(m-n)/span;
 let axial=(stretched-span)/span;
 let limit=yieldStrain*(1.-.38*work);
 let excess=max(0.,bend-limit);
 // Fibre draw hardens as slack runs out. Measure accumulated draw
 let draw=max(0.,span/max(length(rest),1.e-7)-1.);
 let stretch=sign(axial)*max(0.,abs(axial)-yieldStrain-2.*draw);
 if(excess==0.&&stretch==0.){return vec4f(old,work);}
 let dir=normalize(mix(n,m,.12*excess/max(bend,1.e-9)));
 let next=dir*(span*(1.+.045*stretch));
 return vec4f(next-rest,min(1.,work+length(next-r)/(.24*span)));
}

// Jacobi solution of a circular chain of equal-and-opposite edge impulses.
var<workgroup> impulse:array<vec3f,48>;
fn ringCorrection(t:u32,w:f32,v:f32,axis:vec3f,axial:f32,inv:f32,transverse:vec3f,shear:f32)->vec3f{
 let left=(t+47u)%48u;let right=(t+1u)%48u;
 impulse[t]=vec3f(0.);
 workgroupBarrier();
 for(var it=0;it<28;it++){
  let nb=w*impulse[left]+v*impulse[right];
  let trial=transverse+nb;
  let p=axis*((axial+dot(axis,nb))*inv)+(trial-axis*dot(axis,trial))*shear;
  workgroupBarrier();
  impulse[t]=p;
  workgroupBarrier();
 }
 return w*(impulse[left]-impulse[t]);
}

fn quartet(i:u32)->vec3f{
 return .25*(s[i].p.xyz+s[i+12u].p.xyz+s[i+24u].p.xyz+s[i+36u].p.xyz);
}

// Display only. Sample opposing sectors at each end of the winding.
// The plane and axes follow the front plate, including after detachment.
fn coilAlignment(boreRow:u32,lead:u32,count:u32,prior:vec4f)->array<vec4f,2>{
 let ex=s[boreRow].p.xyz-s[boreRow+24u].p.xyz;
 let ey=s[boreRow+12u].p.xyz-s[boreRow+36u].p.xyz;
 let crossAxis=cross(ex,ey);
 let front=crossAxis/max(length(crossAxis),1.e-10);
 let u0=ex/max(length(ex),1.e-10);let v0=cross(front,u0);
 let head=quartet(lead);let tail=quartet(lead+count-48u);
 let center=.5*(quartet(boreRow)+quartet(boreRow+48u));
 let h=head-center;let t=tail-center;
 let xy=vec4f(dot(h,u0),dot(h,v0),dot(t,u0),dot(t,v0));
 let lateral=.5*length(xy.xy+xy.zw);
 let tilt=atan2(length(cross(head-tail,front)),dot(head-tail,front)+1.e-12);
 return array<vec4f,2>(vec4f(lateral,max(lateral,prior.y),tilt,max(tilt,prior.w)),xy);
}
