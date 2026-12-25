// Electrical order follows the braid from the positive terminal, through
// the helix and back along the second braid. Positions are never inferred
// from an axial coil model.
// Existing meter addresses belong to drive zero. Additional series
// circuits have independent voltage, cut lists and contact histories.
fn circuitBase(unit:u32)->u32{return unit*1632u;}
fn openList(unit:u32)->u32{return 880000u-1500u*unit;}
fn driveCount()->u32{return max(1u,u32(u.p[49].w));}
fn driveIndex(i:u32)->u32{
 let unit=u32(nodes[i].wall.w)/20u;
 return select(0u,unit,unit<driveCount());
}
fn driveOffset(i:u32)->u32{return u32(stats[1650][driveIndex(i)]);}
fn ordinal(node:u32)->u32{
 let i=node-driveOffset(node);
 let winding=u32(u.p[49].x);let size=u32(u.p[45].x);
 if(i>=winding&&i<winding+size){return 48u+i-winding;}
 let second=u32(u.p[36].y);
 if(i>=second){return 48u+size+(i-second);}
 return 47u-(i-u32(u.p[36].x));
}
fn conductorNode(o:u32)->u32{
 let size=u32(u.p[45].x);
 if(o<48u){return u32(u.p[36].x)+47u-o;}
 if(o>=size+48u){return u32(u.p[36].y)+o-48u-size;}
 return u32(u.p[49].x)+o-48u;
}
fn shortPair(i:u32,j:u32){
 let unit=driveIndex(i);if(unit!=driveIndex(j)){return;}
 let a=ordinal(i);let b=ordinal(j);
 let width=max(a,b)-min(a,b);
 if(width>2u){atomicMax(&grid[30006u+100u*unit],(width<<16u)|min(a,b));}
}
fn chassisContact(i:u32,j:u32){
 let unit=driveIndex(i);
 // The insulated binding post is deliberately separate from the frame.
 let path=ordinal(i);
 atomicMax(&grid[30044u+100u*unit],((65535u-path)<<16u)|j);
 atomicMax(&grid[30045u+100u*unit],((1u+path)<<16u)|j);
}
fn shortPath(unit:u32)->vec4u{
 let direct=atomicLoad(&grid[30006u+100u*unit]);let first=direct&65535u;let span=direct>>16u;
 let lo=atomicLoad(&grid[30044u+100u*unit]);let hi=atomicLoad(&grid[30045u+100u*unit]);
 if(lo!=0u){
  let a=65535u-(lo>>16u);
  let grounded=u.p[8].z>.5;
  let b=select((hi>>16u)-1u,u32(u.p[45].x)+95u,grounded);
  if(b>a+max(2u,span)){return vec4u(a,b,(lo&65535u)+1u,select((hi&65535u)+1u,0u,grounded));}
 }
 return vec4u(first,first+span,0u,0u);
}
fn inBranch(i:u32,path:vec4u)->bool{
 let o=ordinal(i);return o>=path.x&&o<path.y;
}
fn localCurrent(i:u32)->f32{
 let unit=driveIndex(i);
 
 return select(stats[circuitBase(unit)].y,stats[circuitBase(unit)+21u].z,inBranch(i,vec4u(stats[circuitBase(unit)+20u])));
}
// Backward Euler for two magnetically coupled winding sections. A
// conducting bridge is in parallel with the inner section. Even with
// a bypass, a moving shorted turn develops EMF and braking torque.
fn electrical(unit:u32,path:vec4u,fraction:f32,resistance:f32,z:f32,source:f32,emf:f32,branchEmf:f32,broken:bool)->vec4f{
 let old=stats[circuitBase(unit)].y;let previous=stats[circuitBase(unit)+21u].z;
 let closed=path.y>path.x;
 let f=fraction;let g=1.-f;
 let contacts=select(1.,2.,path.w!=0u);
 let rc=u.p[8].x*contacts;
 let braidR=stats[12750u+96u+u32(u.p[45].x)].y;
 let bypassR=resistance*f+(stats[12750u+path.y].y-stats[12750u+path.x].y);
 let seriesR=resistance+braidR-bypassR+stats[circuitBase(unit)+28u].x;
 let mutual=.94*f*g*z;
 let a=g*z-mutual;let b=f*z-mutual;
 // Series capacitor sees the supply current, including a shorted branch.
 let stepC=u.p[42].z;
 let applied=source-stats[select(295u,1661u,unit>0u)].x;
 let aa=seriesR+a+rc+stepC;let ab=mutual-rc;let bb=bypassR+b+rc;
 let prior=select(old,previous,all(vec4u(stats[circuitBase(unit)+20u]).xy==path.xy));
 let x=applied-emf+branchEmf+a*old+mutual*prior;
 let y= -branchEmf+b*prior+mutual*old;
 let det=max(1.e-9,aa*bb-ab*ab);
 var current=(applied-emf+z*old)/(z+seriesR+bypassR+stepC);
 var inner=current;
 if(closed){
  current=(x*bb-ab*y)/det;
  inner=(aa*y-ab*x)/det;
 }
 if(stats[circuitBase(unit)+28u].z>0.){current=x/aa;inner=0.;}
 if(broken){current=0.;inner=0.;}
 stats[select(295u,1661u,unit>0u)].x+=stepC*current;
 let bridge=current-inner;
 let heating=current*current*seriesR+inner*inner*bypassR+bridge*bridge*rc;
 stats[circuitBase(unit)+20u]=vec4f(path);stats[circuitBase(unit)+21u]=vec4f(rc,bridge*bridge*rc,inner,bridge);
 let spike=(current-old)/dt;
 stats[circuitBase(unit)+19u].y=max(stats[circuitBase(unit)+19u].y,abs(current));
 stats[circuitBase(unit)+19u].z=spike;stats[circuitBase(unit)+19u].w=max(stats[circuitBase(unit)+19u].w,abs(spike));
 // Deposit residual inductive energy at the first newly opened joint.
 let opening=atomicExchange(&grid[30046u+100u*unit],0u);
 var energy=stats[circuitBase(unit)+22u].x;
 if(opening!=0u&&old!=0.){
  energy+=.5*u.p[40].z*old*old;
  stats[circuitBase(unit)+22u].z=f32(opening&65535u);stats[circuitBase(unit)+22u].w=f32(opening>>16u);
 }
 // An opening happens once. Accelerating the thermal clock must
 // not multiply the finite magnetic energy stored at that instant.
 let power=energy/.00025;
 stats[circuitBase(unit)+22u].x=max(0.,energy-dt*power);stats[circuitBase(unit)+22u].y=power;
 return vec4f(current,inner,bridge,heating);
}
fn faultHeat(i:u32)->f32{
 let unit=driveIndex(i);let shift=driveOffset(i);
 let path=vec4u(stats[circuitBase(unit)+20u]);
 var heat=select(0.,.5*stats[circuitBase(unit)+22u].y/u.p[44].x,any(vec2f(f32(i))==stats[circuitBase(unit)+22u].zw));
 if(path.y>path.x){
  let a=shift+conductorNode(path.x);let b=shift+conductorNode(path.y);
  let total=stats[circuitBase(unit)+21u].y;
  if(path.z==0u){
   if(i==a||i==b){heat+=.5*total;}
  }else{
   let share=select(.5,.25,path.w!=0u)*total;
   if(i==a||i+1u==path.z){heat+=share;}
   if(path.w!=0u&&(i==b||i+1u==path.w)){heat+=share;}
  }
 }
 if(stats[circuitBase(unit)+28u].y>0.){
  let joint=atomicLoad(&grid[882000u+i]);
  if(joint!=0u){heat+=.5*stats[circuitBase(unit)].y*stats[circuitBase(unit)].y*u.p[8].x*f32(joint);}
 }
 return heat;
}

// Severed copper keeps its mechanical cut. Only conductive touching ends
// or a measured bridge spanning the open section can carry current.
fn checkContinuity(unit:u32,path:vec4u)->bool{
 let count=atomicLoad(&grid[30003u+100u*unit]);
 var touching=0u;var blocked=false;var bypass=false;
 for(var k=0u;k<count;k++){
  let pair=atomicLoad(&grid[openList(unit)+k]);
  let a=pair>>16u;let b=pair&65535u;
  atomicStore(&grid[882000u+a],0u);atomicStore(&grid[882000u+b],0u);
 }
 for(var k=0u;k<count;k++){
  let pair=atomicLoad(&grid[openList(unit)+k]);let a=pair>>16u;let b=pair&65535u;
  let post=nodes[a].wall.w%20.==13.||nodes[b].wall.w%20.==13.;
  if(!post&&path.y>path.x&&min(ordinal(a),ordinal(b))>=path.x&&max(ordinal(a),ordinal(b))<=path.y){bypass=true;continue;}
  if(distance(s[a].p.xyz,s[b].p.xyz)<=min(nodes[a].range.z+nodes[b].range.z,.72*distance(nodes[a].r.xyz,nodes[b].r.xyz))){
   touching++;
   atomicAdd(&grid[882000u+a],1u);atomicAdd(&grid[882000u+b],1u);
  }else{blocked=true;}
 }
 stats[circuitBase(unit)+28u]=vec4f(f32(touching)*u.p[8].x,f32(touching),select(0.,1.,bypass),0.);
 return blocked;
}
