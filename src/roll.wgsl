// Statically condensed long-wave response of two rubber skins.
// The three seat points form a moving orthonormal material frame.
// Transpose derivatives send the force AND moment to those points.
fn rollSector(t:u32){
 let j=t/48u;let h=t%48u;
 let desc=stats[1700u+j];let lip=u32(desc.x)+h;
 let seat=u32(desc.y)+h;
 let minus=u32(desc.y)-48u+(h+47u)%48u;
 let plus=u32(desc.y)-48u+(h+1u)%48u;
 let diagonals=stats[3100u+t/2u];
 let pair=vec2u(select(diagonals.xy,diagonals.zw,t%2u==1u));
 var live=1.;
 if(atomicLoad(&cuts[pair.x])!=0u||atomicLoad(&cuts[pair.y])!=0u){live=0.;}
 for(var face=0u;face<2u;face++){
  for(var k=0u;k<18u;k++){
   let index=36u*t+18u*face+k;
   let link=u32(stats[1800u+index/4u][index%4u]);
   if(atomicLoad(&cuts[link])!=0u){live-=.5;break;}
  }
 }
 let a=.5*(s[plus].p.xyz+s[minus].p.xyz)-s[seat].p.xyz;
 let b=s[plus].p.xyz-s[minus].p.xyz;
 let va=.5*(s[plus].v.xyz+s[minus].v.xyz)-s[seat].v.xyz;
 let vb=s[plus].v.xyz-s[minus].v.xyz;
 let r=length(a);let n=cross(a,b);
 let out=6200u+4u*t;
 if(r<1.e-5||length(n)<1.e-7||live<=0.){
  for(var k=0u;k<4u;k++){stats[out+k]=vec4f(0.);}return;
 }
 let x=a/r;let z=normalize(n);let y=cross(z,x);
 let height=dot(b,y);let bias=dot(b,x);
 let wy= -dot(va,z)/r;
 let spin=vec3f((dot(vb,z)+bias*wy)/height,wy,dot(va,y)/r);
 let R=mat3x3f(x,y,z);
 let a0=normalize(.5*(nodes[plus].r.xyz+nodes[minus].r.xyz)-nodes[seat].r.xyz);
 let z0=normalize(cross(a0,nodes[plus].r.xyz-nodes[minus].r.xyz));
 let refFrame=mat3x3f(a0,cross(z0,a0),z0);
 let d=transpose(R)*(s[lip].p.xyz-s[seat].p.xyz);
 let delta=d-transpose(refFrame)*(nodes[lip].r.xyz-nodes[seat].r.xyz);
 let rate=transpose(R)*(s[lip].v.xyz-s[seat].v.xyz)-cross(spin,d);
 let stroke=select(.194*stats[1330u+j].z,u.p[40].y,j==0u);
 let strain=abs(delta.z)/stroke;
 // Retain the largest excursion on each half cycle until the lip
 // crosses the opposite dead band. Static offset and chatter do no work.
 // Slots 32..175 travel with recorded states, one writer per sector.
 let address=32u+t;
 var hist=stats[address];
 let excursion=delta.z/stats[1644][j];
 if(abs(excursion)>.35){
  if(hist.x*excursion<0.){
   let swing=abs(hist.x);
   let flex=smoothstep(.66,1.36,swing);
   let peel=smoothstep(1.09,1.53,swing);
   let resistance=select(1.,1.75,j==0u&&u.p[16].z==1.);
   hist.y=min(1.,hist.y+flex*flex/(48000.*resistance));
   hist.z=min(1.,hist.z+peel*peel/12000.);
   hist.x=0.;
  }
  if(abs(excursion)>abs(hist.x)){hist.x=excursion;}
  stats[address]=hist;
 }
 // As the roll unfolds, tension builds sharply. Limit the tangent to
 // the integration bandwidth of the lighter endpoint, never its travel.
 let rise=max(0.,strain-.72);
 let curve=2.;
 let stiffnessLimit=.045/(dt*dt*(nodes[lip].r.w+nodes[seat].r.w));
 let axial=min(1.+curve*rise*rise,max(1.,stiffnessLimit/desc.z));
 let local= -live*(1.-.12*hist.y)*(desc.z*vec3f(8.,9.,axial)*delta+desc.w*vec3f(5.,5.,1.)*rate);
 let f=R*local;let torque= -cross(d,local);
 let fb=z*(torque.x/height);
 let fa=y*(torque.z/r)-z*((torque.y+bias*torque.x/height)/r);
 stats[out]=vec4f(f,0.);
 stats[out+1u]=vec4f(-f-fa,0.);
 stats[out+2u]=vec4f(.5*fa-fb,0.);
 stats[out+3u]=vec4f(.5*fa+fb,0.);
}
fn rollReaction(i:u32,j:u32)->vec3f{
 let desc=stats[1700u+j];let lip=u32(desc.x);let seat=u32(desc.y);
 let base=6200u+192u*j;
 if(i>=lip&&i<lip+48u){return stats[base+4u*(i-lip)].xyz;}
 if(i>=seat&&i<seat+48u){return stats[base+4u*(i-seat)+1u].xyz;}
 if(i>=seat-48u&&i<seat){
  let h=i+48u-seat;
  return stats[base+4u*((h+1u)%48u)+2u].xyz+stats[base+4u*((h+47u)%48u)+3u].xyz;
 }
 return vec3f(0.);
}

// A radial yarn can unfold freely until the crimp is taken up. Measure
// the chord in world space so rigid rotation or translation costs no energy.
// Pairwise forces conserve both momentum and torque after a partial tear.
fn warpSector(t:u32){
 let j=t/48u;let h=t%48u;let spec=stats[1710u+j];
 let left=u32(spec.x)+h;let right=u32(spec.y)+h;
 let chord=s[right].p.xyz-s[left].p.xyz;
 let lengthNow=length(chord);
 let rest=nodes[right].r.xyz-nodes[left].r.xyz;
 let free=sqrt(dot(rest,rest)+spec.w*spec.w);
 let addr=6800u+t;
 stats[addr]=vec4f(0.);
 if(lengthNow<=free){return;}
 var material=1.;
 for(var k=0u;k<u32(stats[4920u+j*5u].x);k++){
  let base=510000u+2592u*j+3u*(48u*k+h);
  // The first pair of keys goes around the hoop. The next key is
  // the radial stitch that carries this yarn across the current fold.
  let stitch=u32(stats[base+1u].x);
  if(atomicLoad(&cuts[stitch])!=0u){return;}
  let ends=vec2u(stats[base].xy);
  material=min(material,1.-max(s[ends.x].th.z,s[ends.y].th.z));
 }
 let direction=chord/lengthNow;
 let excess=lengthNow-free;
 let mass=1./(nodes[left].r.w+nodes[right].r.w);
 let tangent=min(.75*spec.z/free,.36*mass/(dt*dt))*material;
 let rate=dot(s[right].v.xyz-s[left].v.xyz,direction);
 let tension=max(0.,tangent*excess+.42*sqrt(mass*tangent)*rate);
 stats[addr]=vec4f(direction*tension*smoothstep(0.,.018*free,excess),0.);
}
fn warpLoad(i:u32)->vec3f{
 var result=vec3f(0.);
 for(var j=0u;j+1u<u32(u.p[37].w);j++){
  let ends=vec2u(stats[1710u+j].xy);
  if(i-ends.x<48u){result+=stats[6800u+48u*j+i-ends.x].xyz;}
  if(i-ends.y<48u){result-=stats[6800u+48u*j+i-ends.y].xyz;}
 }
 return result;
}
