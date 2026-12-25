// Dynamic indexed network. State layout is shared with both renderers.
struct State {p:vec4f,v:vec4f,th:vec4f,life:vec4f}
struct Point {r:vec4f,weight:vec4f,wall:vec4f,range:vec4f}
struct Link {a:vec4f,b:vec4f}
struct Config {p:array<vec4f,51>,pcm:array<vec4f,512>}
@group(0) @binding(0) var<uniform> u:Config;
@group(0) @binding(1) var<storage,read> nodes:array<Point>;
@group(0) @binding(2) var<storage,read> links:array<Link>;
@group(0) @binding(3) var<storage,read_write> s:array<State>;
@group(0) @binding(4) var<storage,read_write> tmp:array<State>;
@group(0) @binding(5) var<storage,read_write> stats:array<vec4f>;
@group(0) @binding(6) var<storage,read_write> cuts:array<atomic<u32>>;
@group(0) @binding(7) var<storage,read_write> grid:array<atomic<u32>>;
@group(0) @binding(8) var<storage,read_write> friction:array<vec4f>;
const dt=1./48000.;
fn contactStride()->f32{return max(1.,-u.p[44].w);}
fn iterations(full:u32,minimum:u32)->u32{
 return max(minimum,u32(ceil(f32(full)/sqrt(contactStride()))));
}
// Consume contact impulses exactly once. Chips have their own collision clock.
@compute @workgroup_size(128) fn contactIdle(@builtin(global_invocation_id) gid:vec3u){
 let i=gid.x;
 if(i<768u){findChip(i);}
 if(i<arrayLength(&nodes)){stats[360000u+i]=vec4f(0.);tmp[i].th.y=0.;}
}
fn hash(p:vec3i)->u32{return (u32(p.x)*73856093u^u32(p.y)*19349663u^u32(p.z)*83492791u)&16383u;}
@compute @workgroup_size(128) fn empty(@builtin(global_invocation_id) id:vec3u){
 atomicStore(&grid[id.x],0u);

}
// Local corotation. No position or velocity is prescribed. Rebuild the
// material frame from surviving bonds, including after fragment separation.
fn frameAddr(i:u32)->u32{return 235000u+i*4u;}
fn basis(i:u32)->mat3x3f{
 let k=frameAddr(i);return mat3x3f(stats[k].xyz,stats[k+1u].xyz,stats[k+2u].xyz);
}
fn angular(i:u32)->vec4f{return stats[frameAddr(i)+3u];}
// Use eight workers per node on the covariance and inertia sums.
struct FrameTerms {m:mat3x3f,inertia:mat3x3f,av:vec3f,w:f32}
var<workgroup> frames:array<FrameTerms,128>;
@compute @workgroup_size(128) fn localFrames(@builtin(global_invocation_id) gid:vec3u,@builtin(local_invocation_index) tid:u32){
 let i=min(gid.x/8u,arrayLength(&nodes)-1u);let lane=tid%8u;
 let node=nodes[i];let point=s[i];
 var m=mat3x3f();var inertia=mat3x3f();var av=vec3f(0.);var weight=0.;
 for(var j=u32(node.range.x)+lane;j<u32(node.range.x+node.range.y);j+=8u){
  let link=links[j];let other=u32(link.a.x);
  if(atomicLoad(&cuts[u32(link.a.y)])!=0u){continue;}
  // Thread engagement transmits axial force and bearing through boltSolve.
  // Its condensed EA/L is not a bending stiffness of either local surface.
  if(link.b.y==5.||link.b.y==6.){continue;}
  let family=u32(node.wall.w)%20u;
  let neighbor=u32(nodes[other].wall.w)%20u;
  // A dissimilar attachment can exert force, but cannot rotate the
  // constitutive frame of a sheet independently of that sheet.
  let crown=diaphragm(node.wall.w)&&diaphragm(nodes[other].wall.w);
  if((family==3u||family==1u||family==12u)&&neighbor!=family&&!crown){continue;}
  let reference=nodes[other].r.xyz-node.r.xyz;
  let current=s[other].p.xyz-point.p.xyz;
  let velocity=s[other].v.xyz-point.v.xyz;
  let k=link.a.z*select(1.,.04,link.b.y==4.||link.b.y==2.);
  let scale=k;
  m+=outer(current,reference)*scale;weight+=k*dot(reference,reference);
  inertia+=(identity3*dot(current,current)-outer(current,current))*scale;
  av+=cross(current,velocity)*scale;
 }
 frames[tid]=FrameTerms(m,inertia,av,weight);
 workgroupBarrier();
 if(lane!=0u||gid.x/8u>=arrayLength(&nodes)){return;}
 for(var offset=1u;offset<8u;offset++){
  let row=frames[tid+offset];
  m+=row.m;inertia+=row.inertia;av+=row.av;weight+=row.w;
 }
 let inv=1./max(weight,1.e-8);
 m*=inv;inertia*=inv;av*=inv;m+=cof(m)*2.;
 if(node.wall.w%20.==3.){inertia+=identity3*.001;}
 let stock=u32(node.wall.w)%20u;
 // The returns of a rolled metal section have finite torsional inertia,
 // including at a narrow spider land with nearly collinear neighbours.
 if(stock==7u||stock==9u||stock==10u){inertia+=identity3*.025;}
 // The finite through-section moment regularizes nearly collinear
 // samples on the head of a bolt and on the crown of a small dome.
 if((u32(node.wall.w)%20u)==16u||(u32(node.wall.w)%20u)==12u){inertia+=identity3*.018;}
 let id=frameAddr(i);
 var w=vec4f(0.);
 if(determinant(m)>1.e-8&&determinant(inertia)>1.e-8){
  m=polarBasis(m);
  w=vec4f(cof(inertia)*av/determinant(inertia),1.);
 }else{m=mat3x3f();}
 stats[id]=vec4f(m[0],0);stats[id+1u]=vec4f(m[1],0);
 stats[id+2u]=vec4f(m[2],0);stats[id+3u]=w;
}
// Inspection coordinates only. These axes never rotate a node.
fn rimNormal(start:u32)->vec3f{
 let x=s[start].p.xyz-s[start+24u].p.xyz;
 let y=s[start+12u].p.xyz-s[start+36u].p.xyz;
 let normal=cross(x,y);return normal/max(1e-10,length(normal));
}
fn aMicWeight(i:u32,start:u32,center:u32)->f32{
 // The annular diaphragm ends in a complete inner row around a post.
 let annular=(center-start+1u)%24u==0u;
 if(!annular&&i==center){return .009025;}
 let row=(i-start)/24u;
 let r=array<f32,6>(1.,.92,.735,.515,.295,.095);
 return (r[row]*r[row]-select(r[row+1u]*r[row+1u],0.,annular&&i+24u>center))/24.;
}
// Net outward swept volume per chamber. Negative mic codes on panels
// carry the adjoining air regions, including both sides of a divider.
fn airSides(i:u32)->vec4f{
 let item=nodes[i];
 if(item.wall.w==11.){
  let zone=u32(round((-1.-item.range.w)*16.));
  return vec4f(f32(zone/4u),f32(zone%4u)-1.,0.,1.);
 }
 return stats[1401u+driveIndex(i)];
}
fn regionLoads(i:u32)->vec3f{
 let pair=airSides(i);
 var outflow=vec3f(0.);
 if(pair.x>=0.){outflow[u32(pair.x)]=1.;}
 if(pair.y>=0.){outflow[u32(pair.y)]=-1.;}
 return outflow;
}
fn panelArea(i:u32)->vec3f{
 let n=nodes[i];let rot=basis(i);
 return rot*(n.wall.xyz+vec3f(0,0,n.weight.x*stats[1334][u32(n.wall.w)/20u]));
}


// A sector uses the actual bore, local tangent and corresponding ferrite
// cell. Store dl x B for integration, reciprocal back EMF and plate reaction.
fn fieldVector(i:u32)->vec3f{
 let shift=driveOffset(i);let winding=shift+u32(u.p[49].x);
 let bore=driveOffset(i)+u32(u.p[49].y);
 let size=u32(u.p[45].x);
 let h=(i-winding)%48u;
 let sector=h/2u;
 let r=u.p[45].y;
 let magnet=shift+u32(u.p[49].z)+sector*8u;
 let steel=bore+2u*sector;
 let front=distance(s[magnet].p.xyz,s[steel+96u].p.xyz);
 let back=distance(s[magnet+4u].p.xyz,s[steel+192u].p.xyz);
 let field=magnetCoupling(front,back,r);
 let source=s[bore+h].p.xyz;
 let radial=normalize(source-s[bore+(h+24u)%48u].p.xyz);
 let across=s[bore+(h+1u)%48u].p.xyz-s[bore+(h+47u)%48u].p.xyz;
 let axis=normalize(cross(radial,across));
 let relative=s[i].p.xyz-source;
 let rest=nodes[i].r.xyz-nodes[bore+h].r.xyz;
 let travel=dot(relative,axis)-dot(rest,normalize(cross(nodes[bore+h].r.xyz-nodes[bore+(h+24u)%48u].r.xyz,nodes[bore+(h+1u)%48u].r.xyz-nodes[bore+(h+47u)%48u].r.xyz)));
 let radialError=length(relative-axis*dot(relative,axis)+length(nodes[bore+h].r.xyz-nodes[bore+(h+24u)%48u].r.xyz)*.5*radial)-stats[1620].w;
 let gapRadius=length(nodes[bore+h].r.xyz-nodes[bore+(h+24u)%48u].r.xyz)*.5;
 let width=max(.00012,.8*(gapRadius-stats[1620].w));
 let proximity=1.-smoothstep(.5*width,3.*width,abs(radialError));
 let axial=1./(1.+pow(abs(travel)/u.p[40].y*.81,4.));
 let low=max(winding,i-1u);let high=min(winding+size-1u,i+1u);
 let dl=s[high].p.xyz-s[low].p.xyz;
 let direction=dl/max(1.e-8,length(dl));
 return cross(radial,direction)*(field*axial*proximity/f32(size));
}
// Air film from each winding patch to its sector of top plate. Use the
// same conductance at both endpoints. Moving the whole driver adds no flow.
fn gapWatts(i:u32,j:u32)->f32{
 let r=u.p[45].y;
 let span=length(s[i].p.xyz-s[j].p.xyz);
 let gap=max(.0001,length(nodes[j].r.xy-nodes[i].r.xy)-nodes[i].range.z);
 let overlap=1.-smoothstep(.15*r,.32*r,span);
 let area=6.283185*stats[1620].w*.204*r/u.p[45].x;
 return area*.026/gap*overlap*(s[i].th.x-s[j].th.x);
}
// Archard wear, integrated over loaded sliding distance. The contact
// patch and hot enamel hardness are estimates, in SI units.
fn abrasion(i:u32,load:f32,slip:f32)->f32{
 let radius=nodes[i].range.z;
 let area=.32*radius*radius;
 let hardness=mix(2.e8,1.e7,smoothstep(155.,245.,s[i].th.x));
 return .00012*load*slip*dt/(area*hardness*.000012);
}
fn immune(bit:u32)->bool{return (u32(u.p[10].w)&bit)!=0u;}
// Remove rigid transport from the cavity and baffled microphone flux.
// Four cabinet seats supply a velocity field. This never drives a node.
var<workgroup> carrier:vec3f;
var<workgroup> origin:vec3f;
var<workgroup> spinAir:vec3f;
fn baffleMotion(){
 let ids=vec4u(stats[1566]);
 let a=s[ids.x];let b=s[ids.y];let c=s[ids.z];let d=s[ids.w];
 origin=.25*(a.p.xyz+b.p.xyz+c.p.xyz+d.p.xyz);
 carrier=.25*(a.v.xyz+b.v.xyz+c.v.xyz+d.v.xyz);
 let x=a.p.xyz-c.p.xyz;let y=b.p.xyz-d.p.xyz;
 let z=cross(x,y);let nz=z/max(length(z),1e-10);
 let wx=cross(x,a.v.xyz-c.v.xyz)/max(dot(x,x),1e-10);
 let wy=cross(y,b.v.xyz-d.v.xyz)/max(dot(y,y),1e-10);
 // Complete the missing component of wx using the second diameter.
 let along=cross(y,nz);
 spinAir=wx+x*(dot(wy-wx,along)/max(dot(x,along),.1*length(x)*length(y)+1e-12));
}
var<workgroup> extra:array<vec4f,128>;
var<workgroup> effective:array<vec4f,128>;
var<workgroup> cooled:array<f32,128>;
var<workgroup> gaps:array<vec4f,128>;
fn coilOverlap(wire:vec3f,plate:vec3f)->f32{
 return 1.-smoothstep(.15*u.p[45].y,.32*u.p[45].y,distance(wire,plate));
}
var<workgroup> combustion:array<vec4f,128>;
var<workgroup> heat:array<vec4f,128>;
var<workgroup> motor:array<vec4f,128>;
var<workgroup> fire:array<vec4f,128>;
var<workgroup> sums:array<vec4f,128>;
fn reduceDrive(id:u32){
 for(var k=64u;k>0u;k/=2u){
  if(id<k){
   extra[id]+=extra[id+k];cooled[id]+=cooled[id+k];effective[id]+=effective[id+k];let hot=combustion[id];let more=combustion[id+k];
   combustion[id]=vec4f(hot.xy+more.xy,max(hot.zw,more.zw));
   gaps[id]+=gaps[id+k];sums[id]+=sums[id+k];heat[id]=max(heat[id],heat[id+k]);motor[id]+=motor[id+k];fire[id]+=fire[id+k];}workgroupBarrier();
 }

}
@compute @workgroup_size(128) fn insert(@builtin(global_invocation_id) gid:vec3u,@builtin(local_invocation_index) id:u32){
 if(id==0u){baffleMotion();}
 workgroupBarrier();
 if(gid.x<768u){indexChip(gid.x);}
 extra[id]=vec4f(0.);cooled[id]=0.;var sensitivity=vec4f(0.);var net=vec4f(0.);var thermal=net;var center=net;var flame=net;var burning=net;var gap=vec4f(0.);
 let record=u.p[44].y>.5;
 let tick=stats[3].w;
 let start=126000u+48u*u32(tick-u.p[41].w);

 let i=gid.x;
 if(i<48u*u32(u.p[36].w)){rollSector(i);}
 if(i<48u*(u32(u.p[37].w)-1u)){warpSector(i);}
 if(i<arrayLength(&nodes)){
 let a=hash(vec3i(floor(s[i].p.xyz/u.p[40].x)));
 let old=atomicExchange(&grid[a],i+1u);atomicStore(&grid[48000u+i],old);
 if(nodes[i].wall.w%20.==4.||nodes[i].wall.w%20.==5.){
  indexStrand(i,s[i].p.xyz,sweepCell());
 }
  let n=nodes[i];let v=s[i].v.xyz;
  let unitIndex=u32(n.wall.w)/20u;let rim=u32(stats[1330u+unitIndex].w);
  let front=rimNormal(rim);
  let facing=select(select(1.,-1.,driveIndex(i)>0u),stats[1402].w,driveIndex(i)>0u&&u.p[42].w==3.);
  let x=dot(s[i].p.xyz-s[rim].p.xyz,front)-facing*(n.r.z-nodes[rim].r.z);
  let mat=u32(n.wall.w)%20u;
  if(n.range.w<=-2.){
   let j=u32(-2.-n.range.w);
   let opening=max(0.,dot(s[i].p.xyz-s[j].p.xyz,front)-facing*(n.r.z-nodes[j].r.z)-.00015);
   gap[unitIndex]+=opening/stats[1333][unitIndex];
  }
  let t=s[i].th.x;
  let acoustic=v-carrier-cross(spinAir,s[i].p.xyz-origin);
  var q=dot(acoustic,basis(i)[2])*n.weight.x;
  if(record&&u.p[48].z>0.&&n.range.w>=16.&&driveIndex(i)==0u){
   let j=u32(n.range.w)-16u;
   let cfg=stats[1350u+j*3u];let diameter=stats[1351u+j*3u].w;
   q=dot(acoustic,basis(i)*stats[1385u+j].xyz)*.785398*diameter*diameter*aMicWeight(i,u32(cfg.z),u32(cfg.w));
  }
  if(u.p[42].w==2.){net.w+=q;}
  if(u.p[42].w==3.){
   let swept=dot(acoustic,panelArea(i))*regionLoads(i);
   net+=vec4f(swept.x,0.,x*n.weight.y,swept.y);
   gap.w+=swept.z;
   if(record&&n.range.w>=0.){
    let side=airSides(i);
    let exterior=select(0.,1.,side.y<0.)-select(0.,1.,side.x<0.);
    if(exterior!=0.){atomicAdd(&grid[start+u32(n.range.w)],bitcast<u32>(i32(round(exterior*q*stats[1565].x))));}
   }
  }else{
  if(record&&n.range.w>=0.&&u.p[42].w!=2.){atomicAdd(&grid[start+u32(n.range.w)],bitcast<u32>(i32(round(q*stats[1565].x))));}
  net+=vec4f(dot(acoustic,panelArea(i)),0.,x*n.weight.y,select(0.,x*n.weight.z,unitIndex==1u));
  if(unitIndex==2u){gap.w=x*n.weight.z;}
  }
  if(n.wall.w==8.){center.x-=x*n.weight.w;}

  if(mat==4u){
   let dl=fieldVector(i);
   let shift=driveOffset(i);let returnNode=shift+u32(u.p[49].y)+(i-shift-u32(u.p[49].x))%48u;
   // Sample the pole velocity at the wire, including rotation of the pole.
   let gapVelocity=v-s[returnNode].v.xyz-cross(angular(returnNode).xyz,s[i].p.xyz-s[returnNode].p.xyz);
   cooled[id]=coilOverlap(s[i].p.xyz,s[returnNode].p.xyz)*(t-20.)/u.p[45].x;
   let emf=dot(dl,gapVelocity);
   // The optional brake reacts through the same local field as the motor.
   // It loses authority as winding segments leave the magnetic gap.
   let brake=u.p[44].z*u.p[45].z*emf*u.p[45].x;
   stats[16000u+i]=vec4f(dl,brake);
   if(shift==0u){net.y+=emf;
   if(inBranch(i,shortPath(0u))){center.y+=emf;}
   sensitivity+=vec4f(dot(dl,front),x*n.weight.w,0.,0.);
   }else{cooled[id]=0.;extra[id].x=emf;extra[id].y=t/u.p[45].x;extra[id].z=select(0.,emf,inBranch(i,shortPath(unitIndex)));}
  }
  if(n.wall.w==12.){
   // Cap velocity in the instantaneous frame of the pole face. Detached
   // pieces lose their share of the seal as they leave the mouth.
   let chamber=stats[1626];
   let pole=u32(u.p[49].y)+432u+(i-u32(chamber.z))%48u;
   let arm=s[i].p.xyz-s[pole].p.xyz;
   let local=transpose(basis(pole))*arm-(n.r.xyz-nodes[pole].r.xyz);
   let over=max(0.,abs(local.z)-u.p[40].y);
   let seal=1.-smoothstep(.12,.88,length(vec3f(local.xy,over))/stats[1625].w);
   let relative=v-s[pole].v.xyz-cross(angular(pole).xyz,arm);
   let share=n.weight.x*chamber.y*(1.-s[i].th.z)*seal;
   sensitivity.z+=dot(relative,basis(pole)[2])*share;
   sensitivity.w+=share;
  }
  if(n.wall.w==4.){center.z+=t*n.weight.w;thermal.x=max(thermal.x,t);}
  if(mat==3u&&s[i].life.x>0.){burning.x+=1.;}
  if(mat==2u&&s[i].life.x>0.){burning.y+=1.;}
  if(mat==5u){burning.z=max(burning.z,t);}
  burning.w=max(burning.w,t);
  if(mat==3u){thermal.y=max(thermal.y,t);}
  if(mat==2u){thermal.z=max(thermal.z,t+s[i].th.w);}
  if(n.wall.w==1.){thermal.w=max(thermal.w,t);center.w+=select(0.,1.,s[i].life.x>0.); }
  flame+=vec4f(s[i].p.xyz,1.)*s[i].life.x;
 }
 effective[id]=sensitivity;combustion[id]=burning;gaps[id]=gap;heat[id]=thermal;motor[id]=center;fire[id]=flame;sums[id]=net;workgroupBarrier();
 reduceDrive(id);
 if(id==0u){
  let off=14000u+(i/128u)*8u;
  stats[off+7u]=vec4f(cooled[0],extra[0].xyz);
  stats[off]=gaps[0];stats[off+6u]=effective[0];
  stats[off+1u]=combustion[0];stats[off+2u]=heat[0];stats[off+3u]=motor[0];
  stats[off+4u]=fire[0];stats[off+5u]=sums[0];
 }
}
// Staggered pressure and volume velocity in the padded bass line.
// Read both old pressure samples before overwriting the upstream cell.
fn lineStep(volume:f32,vent:f32)->f32{
 var incoming= -volume;
 for(var j=0u;j<64u;j++){
  let c=stats[1400u+j];
  let here=stats[1500u+j];
  let outflow=(here.y+c.y*(here.x-stats[1501u+j].x))*c.z;
  let p=(here.x+c.x*(incoming-outflow))/(1.+select(0.,vent*c.x,j==0u));
  stats[1500u+j]=vec4f(p,outflow,0.,0.);
  incoming=outflow;
 }
 return stats[1500].x;
}
// The three auxiliary motors are compact ring discretizations. Average
// velocity is reciprocal to the Lorentz force on the 24 winding sectors.
fn hornStep(volume:f32)->f32{
 var incoming=volume;
 for(var j=0u;j<24u;j++){
  let c=stats[1400u+j];
  let here=stats[1500u+j];
  let outflow=(here.y+c.y*(here.x-stats[1501u+j].x))*c.z;
  stats[1500u+j]=vec4f(here.x+c.x*(incoming-outflow),outflow,0.,0.);
  incoming=outflow;
 }
 return stats[1500].x;
}
fn headStep(input:f32,reduced:bool)->f32{
 let feed=u32(u.p[48].z)-1u;
 var band=input;
 // Cascaded one-pole splits leave complementary residuals at each junction.
 for(var j=0u;j<3u;j++){
  let freq=select(select(3500.,880.,j==1u),220.,j==0u);
  if(u.p[42].w==1.&&j==1u){continue;}
  let low=mix(band,stats[1343][j],exp(-6.283185*freq*dt));
  stats[1343][j]=low;
  band-=low;
 }
 for(var j=0u;j<3u;j++){
  if(u.p[42].w==3.&&j>0u){break;}
  let cfg=stats[1350u+3u*j];
  let elec=stats[1351u+3u*j];
  let prev=stats[1340u+j];
  var temp=0.;var speed=0.;var failed=prev.w>0.;
  let first=u32(cfg.x);let steel=u32(cfg.y);
  var motion=stats[1378u+j];
  if(reduced){speed=motion.y;temp=max(20.,prev.z);}
  let full=j+1u<driveCount();
  if(full&&!reduced){temp=extra[0].y;speed=extra[0].x;}
  for(var h=0u;h<24u&&!reduced&&!full;h++){
   let key=u32(stats[1360u+6u*j+h/4u][h%4u]);
   failed=failed||atomicLoad(&cuts[key])!=0u||(!immune(1u)&&s[first+h].th.x>=1085.);
   temp+=s[first+h].th.x/24.;
   speed+=dot(s[first+h].v.xyz-s[steel+h].v.xyz,basis(steel+h)*stats[1385u+j].xyz)/24.;
  }
  var volts=select(0.,input,feed==j+2u);
  if(feed==0u){volts=select(stats[1343][j+1u],band,j==2u);}
  if(u.p[42].w==1.&&j==0u){
   volts=select(volts,stats[1343].x,feed==0u);
   if(feed==1u){volts=input;}
  }
  if(u.p[42].w==3.){volts=input*stats[1402].z;}
  let z=elec.y/dt;let ohms=elec.x*(1.+.00393*(temp-20.));
  var current=select((volts+prev.x*z-elec.z*speed)/(ohms+z),0.,failed);
  if(full&&!reduced){
   let unit=j+1u;
   let path=shortPath(unit);
   failed=checkContinuity(unit,path);
   let part=clamp(vec2f(path.xy)-48.,vec2f(0.),vec2f(u.p[45].x));
   let fraction=(part.y-part.x)/u.p[45].x;
   let solution=electrical(unit,path,fraction,ohms,z,volts,elec.z*speed,elec.z*extra[0].z,failed);
   current=solution.x;
   stats[circuitBase(unit)]=vec4f(volts,current,solution.w,fraction);
   atomicStore(&grid[30006u+100u*unit],0u);
   atomicStore(&grid[30044u+100u*unit],0u);
   atomicStore(&grid[30045u+100u*unit],0u);
  }
  stats[1340u+j]=vec4f(current,volts,temp,f32(failed));
  // Approximate a matched termination at the inlet of the upper tubes.
  let area=.785398*elec.w*elec.w;
  var force=elec.z*current-1.204*343.*area*speed;
  if(u.p[42].w==1.&&j==0u){
   force=elec.z*current;
   if(reduced){force+=stats[0].z*area;}
  }
  if(reduced){
   let mode=stats[1382u+j];
   let acc=(force-mode.y*motion.x-mode.z*speed)/(mode.x+dt*mode.z+dt*dt*mode.y);
   motion.y+=dt*acc;motion.x+=dt*motion.y;
   stats[1378u+j]=motion;
   stats[1340u+j].z=clamp(temp+dt*u.p[44].x*(ohms*current*current-.03*(temp-20.))/mode.w,20.,1800.);
  }
  stats[1344u+j]=vec4f(force/24.,ohms*current*current/24.,speed,area);
 }
 if(u.p[42].w==3.){return input;}
 return select(select(0.,input,feed==1u||feed==5u),stats[1343].x,feed==0u);
}
// Parallel inertive ducts, driven by the measured rate of change of
// trapped volume. Backward Euler handles the small acoustic compliance.
// Positive flow exits the cap. These are cooling estimates only.
fn motorAir(pump:vec2f,exposedRise:f32){
 let geometry=stats[1625];let chamber=stats[1626];
 let bore=geometry.x;let gap=geometry.z;let r=geometry.w;
 let area=vec2f(3.141593*bore*bore,6.283185*r*gap);
 let path=vec2f(geometry.y,.204*u.p[45].y);
 let old=stats[29];
 let mass=1.204*(path+vec2f(1.46*bore,gap))/area;
 let viscous=1.81e-5*path/area*vec2f(8./(bore*bore),12./(gap*gap));
 let loss=viscous+.5*1.204*vec2f(1.5,2.)*abs(old.yz)/(area*area);
 let admittance=1./(mass/dt+loss);
 let residual=old.yz*admittance*mass/dt;
 let storage=chamber.x/(1.204*343.*343.*dt);
 let leak=max(0.,chamber.w-pump.y)*.65*sqrt(2./(1.204*max(1.,abs(old.x))));
 let pressure=(old.x*storage-pump.x-residual.x-residual.y)/(storage+leak+admittance.x+admittance.y);
 let flow=residual+pressure*admittance;
 let speed=flow/area;
 // Heat is limited by both the available air mass and film conductance.
 // The inner stream cools through the former. The outer face still has
 // its independent air film in integrate(). Assume well mixed cabinet air.
 let capacity=1.204*1005.*abs(flow.y);
 let reynolds=1.204*abs(speed.y)*2.*gap/1.81e-5;
 let film=.026*(3.66+.02*pow(reynolds,.8))/(2.*gap);
 let shell=6.283185*r*path.y/(1./film+stats[1602].x/.16);
 let conductance=shell*capacity/max(1.e-10,shell+capacity);
 let watts=conductance*exposedRise;
 stats[29]=vec4f(pressure,flow,conductance);
 stats[30]=vec4f(speed,watts,stats[30].w+watts*dt*u.p[44].x);
}
@compute @workgroup_size(128) fn circuit(@builtin(local_invocation_index) id:u32){
 let record=u.p[44].y>.5;
 let tick=stats[3].w;
 let start=126000u+48u*u32(tick-u.p[41].w);

 if(128u*id<arrayLength(&nodes)){
  let off=14000u+id*8u;
  cooled[id]=stats[off+7u].x;extra[id]=vec4f(stats[off+7u].yzw,0.);
  gaps[id]=stats[off];effective[id]=stats[off+6u];
  combustion[id]=stats[off+1u];heat[id]=stats[off+2u];motor[id]=stats[off+3u];
  fire[id]=stats[off+4u];sums[id]=stats[off+5u];
 }
 workgroupBarrier();
 reduceDrive(id);
 if(id!=0u){return;}
 if(u.p[5].x>=0.&&stats[16].w!=u.p[6].w){
  stats[16]=vec4f(u.p[4].xyz,u.p[6].w);stats[17]=vec4f(u.p[6].xyz,0.);stats[19].x=0.;
 }
 motorAir(effective[0].zw,cooled[0]);
 let alignment=coilAlignment(u32(u.p[49].y),u32(u.p[49].x),u32(u.p[45].x),stats[1338]);
 stats[1338]=alignment[0];stats[1339]=alignment[1];

 let mount=f32(atomicLoad(&grid[30004]));let passive=f32(atomicLoad(&grid[30005]));
 let path=shortPath(0u);
 let broken=checkContinuity(0u,path);
 atomicStore(&grid[30006],0u);atomicStore(&grid[30044],0u);atomicStore(&grid[30045],0u);
 let section=clamp(vec2f(path.xy)-vec2f(48.),vec2f(0.),vec2f(u.p[45].x));
 let loss=(section.y-section.x)/u.p[45].x;
 // Vary the seal with the physical gap, independently of the failure counter.
 let bore=max(vec3f(.00001),.84*vec3f(stats[1330].z,stats[1331].z,stats[1332].z));
 let openArea=min(6.283185*bore*gaps[0].xyz,3.141593*bore*bore);
 let coupled=1.-openArea/(3.141593*bore*bore);
 stats[1334]=vec4f(coupled,0.);
 stats[6]=vec4f(loss,coupled.xy,f32(conductorNode(path.x)));
 stats[7]=vec4f(gaps[0].xy,openArea.xy);
 stats[1329]=vec4f(sums[0].w,gaps[0].w,gaps[0].z,openArea.z);
 let split=1.e-9*f32(atomicExchange(&grid[30056],0u));
 let leak=split+1.e-9*f32(atomicExchange(&grid[30014],0u));
 stats[24]=vec4f(f32(atomicLoad(&grid[30051])),f32(atomicLoad(&grid[30052])),split*1.e6,bitcast<f32>(atomicLoad(&grid[30053])));
 stats[13]=vec4f(f32(atomicLoad(&grid[30015])),f32(atomicLoad(&grid[30016])),f32(atomicExchange(&grid[30017],0u)),f32(atomicExchange(&grid[30018],0u)));
 stats[12]=vec4f(f32(atomicLoad(&grid[30011])),f32(atomicLoad(&grid[30012])),leak*1.e6,max(stats[12].w,leak*1.e6));
 let travel=sums[0].z-motor[0].x;
 let rub=f32(atomicExchange(&grid[30008],0u))*.0001;
 stats[11]=vec4f(rub,max(stats[11].y,rub),f32(atomicLoad(&grid[30010])),0.);
 stats[9]=combustion[0];stats[10]=max(stats[10],combustion[0]);
 stats[5]=heat[0];stats[8]=vec4f(motor[0].w,max(stats[8].y,motor[0].w),max(stats[8].z,heat[0].w),0.);
 let airLeft=select(stats[284].x,1.,tick==0.);
 let oxygen=clamp(airLeft+dt*u.p[44].x*(.8*(1.-airLeft)-.0026*fire[0].w),0.,1.);
 stats[284]=vec4f(oxygen,fire[0].w,stats[284].z+dt*u.p[44].x,0.);
 stats[285]=vec4f(fire[0].xyz/max(.001,fire[0].w),0.);
 stats[287].w=max(heat[0].x,heat[0].y);
 stats[269].w=f32(atomicLoad(&grid[30002]));
 stats[271].w=select(0.,1.,broken);
 stats[293]=vec4f(mount,passive,f32(atomicLoad(&grid[30003])),f32(atomicLoad(&grid[30007])));
 stats[1335]=vec4f(f32(atomicLoad(&grid[30030])),f32(atomicLoad(&grid[30031])),f32(atomicLoad(&grid[30032])),0.);
 stats[294].x=f32(atomicLoad(&grid[30066]));
 stats[294].y=.001*f32(atomicLoad(&grid[30067]))/LIP_WORK;
 stats[294].w=f32(atomicLoad(&grid[30003]));
 let drive=u.p[0];let signal=generateSignal(tick,stats[1].x,u32(tick-u.p[41].w));
 let phase=signal.x;var volts=signal.y;
 if(u.p[48].z>0.||(u.p[42].w==3.&&driveCount()>1u)){volts=headStep(volts,false);}
 let bl=drive.w*effective[0].x;
 let coilTravel=effective[0].y-motor[0].x;
 stats[1336]=strokeEnvelope(stats[1336],coilTravel,phase,stats[1].x);
 stats[1337]=vec4f(coilTravel,max(abs(coilTravel),stats[1337].y),gaps[0].xy);
 let z=u.p[40].z/dt;
 let resistance=drive.z*(1.+.00393*max(0.,motor[0].z-20.));
 let solution=electrical(0u,path,loss,resistance,z,volts,drive.w*sums[0].y,drive.w*motor[0].y,broken);
 let amps=solution.x;
 stats[4]=vec4f(resistance,solution.w,motor[0].z,0.);
 // Electrical history from actual branch currents. Keep first failure
 // separate from the subsequent inductive spike and heat redistribution.
 let windingW=resistance*mix(amps*amps,solution.y*solution.y,loss);
 let mean=mix(stats[26].x,windingW,dt/.025);
 stats[26]=vec4f(mean,max(stats[26].y,heat[0].x),stats[26].z+windingW*dt*u.p[44].x,max(stats[26].w,loss));
 if(broken&&stats[27].x==0.){
  stats[27]=vec4f(f32(atomicLoad(&grid[30047])),bitcast<f32>(atomicLoad(&grid[30048])),stats[284].z,tick*dt);
 }
 stats[3].z=motor[0].z-20.;
 let box=u.p[41]; // acoustic C, vent M, vent R
 var air=0.;
 if(box.y>0.){air=(stats[1].y+dt*stats[0].z/box.y)/(1.+dt*box.z/box.y);}
 if(record&&box.y>0.){atomicStore(&grid[start+32u],bitcast<u32>(i32(round(air*stats[1565].x))));}
 var pressure=(stats[0].z-dt*(sums[0].x+air)/box.x)/(1.+dt*(u.p[40].w+(openArea.x+openArea.y+openArea.z+leak)/(.000001+box.x*1.204*343.)));
 if(u.p[42].w==2.){
  stats[1390].x=hornStep(sums[0].w);
  if(record){atomicStore(&grid[start+32u],bitcast<u32>(i32(round(stats[1523].y*stats[1565].x))));}
 }
 if(u.p[48].z>0.&&u.p[42].w==0.){pressure=lineStep(sums[0].x,(openArea.x+leak)/(1.204*343.));}
 stats[14]=vec4f(bl,drive.w*sums[0].y,f32(atomicLoad(&grid[30029])),0.);
 if(u.p[42].w==3.){
  // One writer advances the staggered air masses. Each internal
  // duct removes precisely the volume that reaches its destination.
  let cfg=vec4u(stats[1400]);
  var rate:array<f32,19>;
  rate[0]=sums[0].x;rate[1]=sums[0].w;rate[2]=gaps[0].w;
  var mouth=32u;
  var fastest=0.;
  for(var k=0u;k<cfg.y;k++){
   let path=stats[1424u+k];let src=u32(path.x);
   var dp=stats[1500u+src].x;
   if(path.y>=0.){dp-=stats[1500u+u32(path.y)].x;}
   let flow=stats[1520u+k].x*path.w+dp*path.z;
   stats[1520u+k].x=flow;rate[src]+=flow;
   fastest=max(fastest,abs(flow)/stats[1446u+k].x);
   if(path.y>=0.){rate[u32(path.y)]-=flow;}
   else{
    air+=flow;
    if(record){atomicStore(&grid[start+mouth],bitcast<u32>(i32(round(flow*stats[1565].x))));}
    mouth++;
   }
  }
  for(var j=0u;j<cfg.x;j++){
   let cell=stats[1404u+j];
   let leakage=select(0.,leak,j==0u);
   let p=(stats[1500u+j].x-cell.x*rate[j])*cell.y/(1.+cell.x*leakage/413.);
   stats[1500u+j].x=p;
  }
  stats[31]=vec4f(stats[1500].x,stats[1501].x,stats[1502].x,fastest);
  pressure=stats[31].x;
 }
 stats[0]=vec4f(volts,amps,pressure,bl*amps);
 stats[1]=vec4f(phase,air,travel,sums[0].w);
 stats[2]=vec4f(sums[0].xy,abs(air)/max(1e-9,u.p[42].x),max(stats[2].w,abs(travel)));
 if(u.p[42].w==3.){stats[2].z=stats[31].w;stats[1].w=0.;}
 let slot=296u+4u*((u32(tick)/4u)%256u);
 let lane=u32(tick)%4u;
 stats[slot][lane]=amps;
 stats[slot+1u][lane]=drive.w*sums[0].y;
 stats[slot+2u][lane]=solution.z;
 stats[slot+3u][lane]=volts;
 stats[3].w=tick+1.;
}
fn brush(i:u32)->f32{return bitcast<f32>(atomicLoad(&grid[132000u+i]));}
// Internal edge reactions are read from the same time slice. Each team
// accumulates forces, heat, peak strain and permanent strain for one node.
const TEAM=4u;
var<workgroup> partialForce:array<vec4f,128>;
// Tensile load surviving a crease. The dome carries biaxial tension.
// In the pressed sheet, fiber pullout limits load transfer at a crack tip.
fn pulpTension(material:f32,strain:f32)->f32{
 let id=u32(material)%20u;
 if(material>20.&&u.p[16].w>.5){return 0.;}
 let takeup=smoothstep(.002,.035,strain);
 if(id==12u){return takeup;}
 if(id==1u&&(material>20.||u.p[7].z==1.)){
  return smoothstep(.0005,.008,strain);
 }
 return 0.;
}
// Empirical specific work scale, 200 moderate strikes at 70 J/kg.
// The first dents compact surface fibres. Deeper crushing progresses slowly.
const LIP_WORK=14000.;
fn lipSet(work:f32)->f32{
 return .36*(1.-exp(-max(0.,work-2.)/95.))+.64*smoothstep(0.,1.35*LIP_WORK,work);
}
var<workgroup> partialHeat:array<vec3f,128>;
@compute @workgroup_size(128) fn internalBonds(@builtin(global_invocation_id) id:vec3u,@builtin(local_invocation_index) tid:u32){
 let i=id.x/TEAM;let lane=tid%TEAM;
 var force=vec3f(0.);var watts=0.;var conduction=0.;
 var peak=0.;var folded=0.;
 if(i<arrayLength(&nodes)){
 let a=nodes[i];let state=s[i];let x=state.p.xyz;let v=state.v.xyz;
 let unitIndex=u32(a.wall.w)/20u;
 let mat=u32(a.wall.w)%20u;
 let T=state.th.x;let heatDt=dt*u.p[44].x;
 let props=thermalStock(a.wall.w);
 let combustible=props.w>0.&&!(mat==3u&&immune(8u));
 folded=state.v.w;
 for(var j=u32(a.range.x)+lane;j<u32(a.range.x+a.range.y);j+=TEAM){
  let e=links[j];let idx=u32(e.a.x);let cut=u32(e.a.y);
  let severed=atomicLoad(&cuts[cut])!=0u;
  if(severed&&e.b.y!=8.&&!(e.b.y>=16.&&e.b.y<=18.)){continue;}
  let b=nodes[idx];let dx=s[idx].p.xyz-x;let dv=s[idx].v.xyz-v;
  if(combustible&&s[idx].life.x>0.){
   // A burning patch has finite width. Use its undeformed pitch so
   // pulling on the paper cannot enlarge the radiating area.
   let pitch=distance(b.r.xyz,a.r.xyz);
   conduction+=adjacentFlame(length(dx),pitch,s[idx].life.x,T);
  }
  var wa=angular(i);var wb=angular(idx);
  if((e.b.y==3.||e.b.y==7.)&&a.wall.w%20.==3.){wb=vec4f(0.);}
  if((e.b.y==3.||e.b.y==7.)&&b.wall.w%20.==3.){wa=vec4f(0.);}
  let count=max(1.,wa.w+wb.w);
  let rotation=(basis(i)*wa.w+basis(idx)*wb.w)*(1./count);
  let spin=(wa.xyz+wb.xyz)/count;
  let oriented=wa.w+wb.w>.5;
  let axis=dx/max(1e-9,length(dx));
  let delta=select(dx-axis*e.b.z,dx-rotation*(b.r.xyz-a.r.xyz),oriented);
  // A bond dashpot cannot add kinetic energy. If the fitted spin
  // overshoots during local buckling, retain only axial dissipation.
  let relative=dv-cross(spin,dx);
  let dvLocal=select(axis*dot(dv,axis),relative,oriented&&dot(dv,relative)>=0.);
  var threshold=e.a.w*u.p[42].y;
  if(e.b.y>=16.&&e.b.y<=18.){
   // Traction/separation on a corotated bond. Compression alone cannot
   // split the panel. Shear and opening contribute to the same history.
   let rest=b.r.xyz-a.r.xyz;
   let normal=select(axis,normalize(rotation*rest+vec3f(1.e-14)),oriented);
   let rawOpening=dot(delta,normal);
   if(severed){
    if(i<idx&&rawOpening>0.){
     let far=atomicLoad(&grid[740000u+cut]);
     if(far!=0u&&atomicLoad(&cuts[far])!=0u){
      atomicAdd(&grid[30056],u32(1.e9*min(.02,rawOpening)*e.b.z*.333333));
     }
    }
    continue;
   }
   let peel=e.b.y==17.;
   let slip=delta-normal*rawOpening;
   var opening=rawOpening;
   let stock=stats[25].z;
   if(stock==7.||((stock==4.||stock==5.)&&peel)){
    // Cell walls collapse under compression. Unloading from the plateau
    // leaves a shorter rest span. Densification restores stiffness.
    let foam=stock==7.;
    let onset=select(.07,.031,foam);
    let crush=min(.64,max(0.,-rawOpening/e.b.z-onset));
    let residual=bitcast<f32>(atomicMax(&grid[900000u+cut],bitcast<u32>(crush)));
    opening+=max(residual,crush)*e.b.z;
   }
   var elasticSlip=slip;
   var fatigue=0.;
   if(stock>=8.&&oriented){
    // A standard linear solid. Store the delayed displacement in the
    // material frame so tumbling fragments cannot acquire creep.
    let addr=1030000u+4u*j;
    let prior=vec3f(bitcast<f32>(atomicLoad(&grid[addr])),bitcast<f32>(atomicLoad(&grid[addr+1u])),bitcast<f32>(atomicLoad(&grid[addr+2u])));
    let local=transpose(rotation)*delta;
    let temp=.5*(T+s[idx].th.x);
    let tau=clamp(120.*exp2((20.-temp)/10.),.00025,1.e5);
    let lag=prior+(local-prior)*(dt/(tau+dt));
    for(var k=0u;k<3u;k++){atomicStore(&grid[addr+k],bitcast<u32>(lag[k]));}
    let delayed=rotation*lag*.13;
    opening-=dot(delayed,normal);
    elasticSlip-=delayed-normal*dot(delayed,normal);
    // Screening index only. Accumulate loaded strain range, not idle
    // ticks. This is not a measured S-N curve or life prediction.
    let demand=length(vec2f(max(0.,opening),.56*length(elasticSlip)))/max(1.e-9,e.a.w);
    let range=length(dvLocal)*dt/max(1.e-9,e.a.w);
    let accumulated=bitcast<f32>(atomicLoad(&grid[addr+3u]));
    fatigue=min(.85,accumulated+range*.000025*pow(clamp(demand-.3,0.,1.),3.));
    atomicStore(&grid[addr+3u],bitcast<u32>(fatigue));
   }
   let strain=length(vec2f(max(0.,opening),.56*u.p[12].z*length(elasticSlip)));
   let hot=max(T,s[idx].th.x);
   let charred=max(state.th.z,s[idx].th.z);
   let healthy=clamp((props.z+165.-hot)/165.,.06,1.)*(1.-.96*charred);
   let scale=u.p[42].y*u.p[12].x*select(1.,u.p[12].w,peel)*healthy*(1.-fatigue);
   let start=max(1.e-8,e.a.w*scale);
   let end=max(1.08*start,e.b.w*scale*u.p[12].y);
   let current=clamp((strain-start)*end/max(1.e-16,strain*(end-start)),0.,1.);
   var history=bitcast<f32>(atomicLoad(&grid[600000u+cut]));
   if(current>history){
    atomicMax(&grid[600000u+cut],bitcast<u32>(current));
    atomicMax(&grid[30053],bitcast<u32>(current));history=current;
   }
   peak=max(peak,strain/e.b.z);
   if(history>=.999999||charred>.94){
    if(atomicExchange(&cuts[cut],1u)==0u){
     releaseFines(min(i,idx),max(i,idx),cut,31u,stats[25].z==6.);
     atomicAdd(&grid[30000],1u);atomicAdd(&grid[select(30051u,30052u,peel)],1u);
    }
    continue;
   }
   let squeeze=normal*min(0.,opening);
   let transfer=1.-history;
   force+=e.a.z*healthy*(squeeze+transfer*(normal*max(0.,opening)+.42*elasticSlip))+dvLocal*e.b.x*transfer;
   conduction+=transfer*(s[idx].th.x-T)*min(1.,a.r.w/b.r.w)*1.1;
   continue;
  }
  if(e.b.y==12.||e.b.y==13.){
   // Brittle interface and plate bond. Compression alone does not open a crack.
   let direction=select(axis,rotation*normalize(b.r.xyz-a.r.xyz),oriented);
   let opening=dot(delta,direction);
   let shear=length(delta-direction*opening);
   if(max(0.,opening)+.83*shear>threshold*u.p[48].y){
    if(atomicExchange(&cuts[cut],1u)==0u){
     atomicAdd(&grid[30000],1u);atomicAdd(&grid[select(30016u,30015u,e.b.y==12.)],1u);
    }
    continue;
   }
   force+=delta*e.a.z+dvLocal*e.b.x;
   conduction+=(s[idx].th.x-T)*min(1.,a.r.w/b.r.w);
   continue;
  }
  if(e.b.y>=8.&&e.b.y<=10.){
   let seam=e.b.y==8.;
   let span=abs(e.b.w);
   let ax=u32(max(1.,floor(span)))-1u;
   let normal=rotation*(sign(e.b.w)*vec3f(select(0.,1.,ax==0u),select(0.,1.,ax==1u),select(0.,1.,ax==2u)));
   let opening=dot(normal,delta);let slip=delta-opening*normal;
   let load=select(length(delta),length(slip)*.7+max(0.,opening),seam);
   let strength=select(u.p[47].w,u.p[47].z,seam);
   if(severed||load>threshold*strength){
    if(!severed&&atomicExchange(&cuts[cut],1u)==0u){
     atomicAdd(&grid[30000],1u);
     if(seam){atomicAdd(&grid[30011],1u);}else if(e.b.y==10.){atomicAdd(&grid[30012],1u);}
    }
    if(seam){
     if(i<idx){atomicAdd(&grid[30014],u32(round(min(.02,max(0.,opening))*fract(span)*1.e10)));}
     if(opening<0.&&length(slip)<u.p[48].x&&opening> -u.p[48].x){
      force+=normal*min(0.,e.a.z*opening+e.b.x*dot(dvLocal,normal));
     }
    }
    continue;
   }
   force+=e.a.z*delta+dvLocal*e.b.x;
   conduction+=(s[idx].th.x-T)*min(1.,a.r.w/b.r.w)*.5;
   continue;
  }
  if(e.b.y<0.){
   let charred=max(state.th.z,s[idx].th.z);
   let stretch=length(dx)/e.b.z-1.;
   if(stretch>threshold*u.p[37].y*(1.-.87*charred)||charred>.94){
    if(atomicExchange(&cuts[cut],1u)==0u){
     if(charred<.90){releaseFines(min(i,idx),max(i,idx),cut,12u,false);}
     atomicAdd(&grid[30000],1u);atomicAdd(&grid[30010],1u);
    }
    continue;
   }
   conduction+=(s[idx].th.x-T)*min(1.,a.r.w/b.r.w)*1.1;
   let local=transpose(rotation)*delta;
   let beyond=clamp(abs(local.z)/(-e.b.y)-1.,0.,2.);
   let stiffness=e.a.z*(1.-.91*charred);
   let mass=1./(a.r.w+b.r.w);
   let loss=min(e.b.x,mass*4800.);
   // The weave resists sliding along the hoop more strongly than
   // radial unfolding. Each pair uses the same material tangent.

   let radial=.5*(a.r.xy+b.r.xy)-stats[1330u+unitIndex].xy;
   let tangent=normalize(vec3f(-radial.y,radial.x,0.));
   let parallel=tangent*dot(tangent,local);
   let transverse=select(58.,360.,unitIndex<driveCount()&&u.p[40].y>=.56*u.p[45].y)*u.p[37].x;
   let k=min(vec3f(stiffness)*vec3f(2.,2.,1.+6.*beyond*beyond),vec3f(mass*8.0e7));
   force+=select(stiffness*delta,rotation*(local*k+parallel*min(stiffness*transverse,mass*8.0e7*min(1.6,u.p[37].x))),oriented)+dvLocal*loss;
   // The crimp in the weave pays out before the yarn takes tensile load.
   // Measure each physical span, never the world-space cone position.
   // The deep two-web suspension uses lower-crimp yarn.
   let crimp=select(.46,.21,unitIndex<driveCount()&&u.p[40].y>=.56*u.p[45].y);
   let slack=sqrt(e.b.z*e.b.z+crimp*e.b.y*e.b.y);
   let taut=max(0.,length(dx)-slack);
   let yarn=min(stiffness*32.,mass*7.5e7);
   force+=axis*(yarn*taut*smoothstep(0.,.3*slack,taut));
   let hoop=rotation*tangent;
   force+=hoop*(dot(hoop,dvLocal)*min(.52*sqrt(mass*stiffness*transverse),mass*5200.));
   continue;
  }
  let dist=max(length(dx),1e-10);let dir=dx/dist;
  let strain=dist/e.b.z-1.;
  peak=max(peak,abs(strain));
  let role=select(i32(e.b.y),1,e.b.y==24.);let hot=max(T,s[idx].th.x);
  let charred=max(state.th.z,s[idx].th.z);
  // A single reciprocal heat flux even for unlike materials.
  let capMin=min(heatCapacity(i),heatCapacity(idx));
  let conduct=select(1.1,4.,role==7||role==2);
  // The narrow adhesive meniscus transfers heat into the diaphragm
  // and along each bonded enamel tail. Both ends use the same flux.
  let adjoining=u32(b.wall.w)%20u;
  if((filmStock(mat)&&(adjoining==5u||adjoining==3u))||(filmStock(adjoining)&&(mat==5u||mat==3u))){
   let footprint=select(.00012,2.*stats[1325].w,role==7)*6.283185*stats[1620].w/144.;
   watts+=gluePower(s[idx].th.x-T,footprint,capMin,heatDt);
  }
  if(role==7&&((filmStock(mat)&&adjoining==4u)||(filmStock(adjoining)&&mat==4u))){
   let arc=6.283185*stats[1620].w/48.;
   let beadWidth=2.*stats[1325].w;
   watts+=gluePower(s[idx].th.x-T,arc*beadWidth/3.,capMin,heatDt);
  }
  if(role!=3){watts+=(s[idx].th.x-T)*conduct*capMin;}
  if(role==3){
   let width=6.283185*stats[1620].w/48.;
   let cap=min(heatCapacity(i),heatCapacity(idx));
   watts+=gluePower(s[idx].th.x-T,width*2.*stats[1325].w,cap,heatDt);
  }
  let neighbor=u32(b.wall.w)%20u;
  let roll=mat==6u||neighbor==6u;
  let capGlue=(mat==1u&&neighbor==12u)||(mat==12u&&neighbor==1u);
  var ageing=1.;
  if(roll){
   threshold*=u.p[2].y;
   // Both directions use the same endpoint and the same material sector.
   let adhesive=mat==1u||neighbor==1u||mat==7u||neighbor==7u;
   let endpoint=select(min(i,idx),select(i,idx,mat==6u),adhesive);
   let profile=stats[1700u+unitIndex];
   let origin=select(stats[1645][unitIndex],select(profile.x,profile.y,mat==7u||neighbor==7u),adhesive);
   let sector=(endpoint+48000u-u32(origin))%48u;
   let wear=stats[32u+48u*unitIndex+sector];
   if(adhesive){
    let peel=smoothstep(.02,1.,wear.z);
    threshold*=1.-peel;
    ageing=1.-.66*peel;
   }else{
    threshold*=1.-.32*wear.y;
    ageing=1.-.12*wear.y;
   }
  }
  let pleat=mat==6u&&neighbor==6u&&u.p[16].z==3.;
  if(pleat&&role==1){
   // A damaged fold concentrates tensile failure locally.
   threshold*=1.-.34*smoothstep(.04,.42,min(state.v.w,s[idx].v.w));
  }
  if(capGlue&&!(unitIndex<driveCount()&&u.p[45].w>.5)){
   // A lap joint distributes a short axial shock through the adhesive
   // fillet. Keep the pull strength control and heat softening independent.
   let gauge=stats[1601u+6u*unitIndex].x;
   threshold*=length(vec2f(1.,3.*gauge/e.b.z))*u.p[2].x*clamp((230.-hot)/85.,.03,1.);
  }
  if(mat==1u&&neighbor==1u){
   threshold*=u.p[2].z;
   // Pulp runs out of tensile strain well before the plastic stocks.
   // Compressive folds remain free. A mature crease reduces tensile reserve.
   if(role==1&&stockPaper(a.wall.w)){
    threshold*=1.-.16*max(state.v.w,s[idx].v.w);
   }
  }
  if(mat==9u||neighbor==9u){threshold*=u.p[2].w;}
  let pulpBond=role==1&&mat==neighbor&&(mat==1u||mat==12u);
  let membraneReserve=select(0.,pulpTension(a.wall.w,strain),pulpBond);
  if(pulpBond&&mat==12u&&(unitIndex==0u||u.p[16].w<.5)){threshold*=1.65;}
  if(pulpBond&&mat==12u){
   // The circumferential pitch approaches zero at the crown.
   // Resolve opening across a finite fracture band (estimated five
   // sheet thicknesses), even for a bond shorter than the caliper.
   let gauge=stats[1601u+6u*unitIndex].x;
   threshold*=length(vec2f(1.,5.*gauge/e.b.z));
  }
  var failure=strain>threshold*(1.-.9*charred)||charred>.94;
  // Kraft carries tension through a buckle. A sharp fold can still split
  // the outer skin, especially after charring.
  if(mat==3u&&neighbor==3u&&role==1){
   let wound=min(i,idx)>=driveOffset(i)+u32(u.p[36].z);
   let crease=smoothstep(.08,.44,max(state.v.w,s[idx].v.w));
   var reserve=select(1.-.37*crease,1.72,wound);
   let end=driveOffset(i)+u32(u.p[49].x);
   let outer=max(i,idx);
   if(outer>=end-96u&&outer<end){
    let tip=outer>=end-48u;
    let work=.001*f32(atomicLoad(&cuts[250000u+select(outer+48u,outer,tip)]));
    // The crushed edge still carries load until pulled apart.
    reserve*=1.-select(.38,.82,tip)*smoothstep(.78*LIP_WORK,1.34*LIP_WORK,work);
   }
   failure=strain>threshold*reserve*(1.-.9*charred)||charred>.94;
  }
  // Co-rotated stamped frame. Store permanent slip in the material
  // frame of each directed bond. Differential rotations measure bending
  // even when the neutral surface retains its original length.
  var metalSet=vec3f(0.);
  var frameLoss=1.;
  let formed=role==1&&e.b.w<0.;
  if(formed&&wa.w>0.&&wb.w>0.){
   let addr=u32(-e.b.w);
   let prior=vec3f(bitcast<f32>(atomicLoad(&grid[addr])),bitcast<f32>(atomicLoad(&grid[addr+1u])),bitcast<f32>(atomicLoad(&grid[addr+2u])));
   let history=bitcast<f32>(atomicLoad(&grid[addr+3u]));
   let reference=b.r.xyz-a.r.xyz;
   let span=max(1e-8,e.b.z);
   let gauge=select(stats[1603u+6u*unitIndex].x,.00075,mat==16u);
   let axis0=reference/span;
   let bend=.5*gauge*length((basis(i)-basis(idx))*axis0)/span;
   let diff=transpose(rotation)*delta-prior;
   let axial=dot(diff,axis0);
   let shear=diff-axial*axis0;
   // A channel can rotate without yielding. Only the stretching
   // fibres and through-gauge curvature consume permanent ductility.
   // A short flange rotates elastically with the spoke. Resolve
   // outer-fibre strain rather than treating that rotation as slip.
   let fiberShear=min(.42,.5*gauge/span);
   let equivalent=length(vec2f(axial,fiberShear*length(shear)))/span;
   let yieldPoint=select(stats[1603u+6u*unitIndex].z,.015,mat==16u)+.025*min(history,1.);
   let fraction=.19*max(0.,equivalent-yieldPoint)/max(equivalent,1e-9);
   let increment=fraction*diff;
   metalSet=prior+increment;
   // Ductile tearing accumulates irreversible stretch and shear.
   // Compressive folding consumes less ductility than pulling the outer skin.
   let plastic=fraction*length(vec2f(max(axial,-.35*axial),fiberShear*length(shear)))/span;
   let capacity=max(.02,.32*u.p[42].y*u.p[2].w);
   let damage=min(1.,history+plastic/capacity);
   if(fraction>0.){
    for(var k=0u;k<3u;k++){atomicStore(&grid[addr+k],bitcast<u32>(metalSet[k]));}
    atomicStore(&grid[addr+3u],bitcast<u32>(damage));
   }
   let fiber=max(0.,strain)+bend;
   // Allow yielded material to lengthen before rupture. The local
   // bending limit still catches a kink at a short channel flange.
   failure=damage>=1.||fiber>(.26-.055*damage)*u.p[42].y*u.p[2].w||charred>.94;
   frameLoss=1.-.68*damage;
  }
  if(role==14){
   failure=strain>threshold*u.p[37].y*(1.-.87*charred)||charred>.94;
  }
  if(role==2||role==4){
   let lug=mat==13u||neighbor==13u;
   var draw=0.;
   if(!lug){draw=stats[select(11500u,830400u,driveIndex(i)>0u)+min(ordinal(i),ordinal(idx))].x;}
   let ductility=select(.32,.54,role==4)*u.p[42].y*clamp((1200.-hot)/600.,.36,1.);
   // Isolated solver spikes are not a severed bundle. Keep immediate
   // rupture for a severe snag, and pullout at the eyelet.
   let rupture=select(max(.65,2.8*threshold),threshold,lug);
   failure=!immune(select(1u,32u,role==4))&&(draw>ductility||strain>rupture||hot>1085.);
  }
  // The runout is continuous copper. Its transition to the braid
  // uses the same tensile and melting rule as any other lead span.
  if(role==23){failure=!immune(1u)&&(hot>=1085.||strain>threshold*clamp(1.-hot/1400.,.2,1.));}
  if(role==19){failure=!immune(32u)&&(strain>threshold||hot>510.);}
  let neighborTurn=role==7&&mat==4u&&neighbor==4u;
  if(role==3||role==7){
   let bond=select(clamp((330.-hot)/120.,.15,1.),1.,immune(2u));
   // Compression can peel the local paper bond. Adjacent enamel
   // bridges carry that turn until actual tensile opening or heat.
   var fatigue=0.;
   if(role==3){
    let start=driveOffset(i)+u32(u.p[49].x);let wire=max(i,idx);
    let distanceToRim=23u-(wire-start)/48u;
    let rim=start-48u+(wire-start)%48u;
    let dose=.001*(f32(atomicLoad(&cuts[250000u+wire]))+
     exp(-.34*f32(distanceToRim))*f32(atomicLoad(&cuts[250000u+rim])));
    fatigue=smoothstep(.65*LIP_WORK,1.35*LIP_WORK,dose);
   }
   failure=(!immune(4u)&&(strain>threshold*bond*(1.-.94*fatigue)))||(!immune(2u)&&hot>320.+26.*sin(f32(cut)*.217));
  }
  if(filmStock(mat)||filmStock(neighbor)){
   let melted=max(select(0.,state.life.y,filmStock(mat)),select(0.,s[idx].life.y,filmStock(neighbor)));
   failure=failure||melted>=.98||strain>threshold*(1.-.96*melted);
   frameLoss*=1.-.97*melted;
  }
  if(role==5||role==6){continue;} // Condensed through-bolt below.
  if(failure){
   if(atomicExchange(&cuts[cut],1u)==0u){
    let stock=select(u.p[7].z==1.,(u.p[16].w < .5),(unitIndex>=driveCount()));
    // Only torn sheet edges shed material. Internal roll struts and
    // adhesive stitches do not represent additional exposed surfaces.
    if(formed){releaseFines(min(i,idx),max(i,idx),cut,34u,true);}
    else if(mat==18u&&neighbor==18u){releaseFines(min(i,idx),max(i,idx),cut,54u,false);}
    else if(role==14&&charred<.90){releaseFines(min(i,idx),max(i,idx),cut,12u,false);}
    else if(role==1&&mat==neighbor&&charred<.90){
     if(stock&&mat==1u){releaseFines(min(i,idx),max(i,idx),cut,5u,false);}
     if(mat==3u){releaseFines(min(i,idx),max(i,idx),cut,6u,false);}
     if(mat==12u){releaseFines(min(i,idx),max(i,idx),cut,30u,false);}
     if(mat==6u){releaseFines(min(i,idx),max(i,idx),cut,2u,false);}
    }
    atomicAdd(&grid[30000],1u);
    if(role==14){atomicAdd(&grid[30010],1u);}
    if(neighborTurn){atomicAdd(&grid[30066],1u);}
    if(role==3){atomicAdd(&grid[30002],1u);}
    if(role==2||role==4){let circuitId=driveIndex(i);let slot=atomicAdd(&grid[30003u+100u*circuitId],1u);atomicStore(&grid[openList(circuitId)+slot],(i<<16u)|idx);if(slot==0u){atomicStore(&grid[30046u+100u*circuitId],(i<<16u)|idx);
      let reason=select(select(1u,2u,role==4),4u,hot>1085.);
      atomicStore(&grid[30047u+100u*circuitId],reason);atomicStore(&grid[30048u+100u*circuitId],bitcast<u32>(hot));}}
    if(role==5||role==6){atomicAdd(&grid[29999+role],1u);atomicAdd(&grid[30030u+max(unitIndex,u32(b.wall.w)/20u)],1u);}
   }
   continue;
  }
  if(role==3||neighborTurn){continue;} // Adhesion block and implicit turn constraints.
  var k=e.a.z*frameLoss;var rest=b.r.xyz-a.r.xyz+metalSet;
  if(e.b.w>0.&&!(a.wall.w==1.&&b.wall.w==1.&&u.p[7].z==2.)){
   let at=u32(e.b.w);
   let old=vec3f(bitcast<f32>(atomicLoad(&grid[at])),bitcast<f32>(atomicLoad(&grid[at+1u])),bitcast<f32>(atomicLoad(&grid[at+2u])));
   let before=bitcast<f32>(atomicLoad(&grid[at+3u]));
   let kraft=mat==3u||b.wall.w%20.==3.;
   let soften=clamp(1.-.002*max(0.,hot-105.)-.65*charred,.17,1.);
   let yieldStrain=select(select(.054,.045,mat==1u&&neighbor==1u&&stockPaper(a.wall.w)),.065*soften,kraft);
   let offset=select(vec3f(0.),transpose(rotation)*delta,oriented);
   var fold=creaseUpdate(rest,offset,old,before,yieldStrain*u.p[46].x);
   if(kraft){
    let end=driveOffset(i)+u32(u.p[49].x);
    let lip=mat==3u&&neighbor==3u&&max(i,idx)>=end-96u;
    fold=plyCrease(rest,offset,old,before,.5*stats[1602].x,.118*soften*u.p[46].x);
    // Axial shortening of the sleeve is limited by densification.
    // The much larger reversible buckling strain belongs to the shell
    // deformation, not repeated plastic shortening on every solve.
    if(mat==3u&&neighbor==3u&&dot(offset-old,rest)<0.){
     let axis=normalize(rest);
     fold=vec4f(fold.xyz-axis*dot(fold.xyz-old,axis),before);
    }
    if(lip&&abs(rest.z)<1e-8){
     // A compacted free edge needs a correspondingly longer hoop.
     // Derive permanent hoop strain from the local plastic shortening,
     // so intact circumferential fibres do not pull the flare flat.
     let tip=min(i,idx)>=end-48u;
     let a0=select(i+48u,i,tip);let b0=select(idx+48u,idx,tip);
     let work=.0005*(f32(atomicLoad(&cuts[250000u+a0]))+f32(atomicLoad(&cuts[250000u+b0])));
     let radial=select(.03*.1*.034,.115*.95*.030,tip)*lipSet(work);
     let extension=dot(rest,fold.xyz)/dot(rest,rest);
     let increment=.055*max(0.,radial/.237-extension);
     fold=vec4f(fold.xyz+rest*increment,min(1.,fold.w+increment));
    }
    if(lip&&abs(rest.z)>.4*length(rest)){
     // Compact the edge only to the extent paid for by normal impact
     // work. Deeper plies are laterally supported by the wrap.
     let rim=max(i,idx);let tip=rim>=end-48u;
     let work=.001*f32(atomicLoad(&cuts[250000u+select(rim+48u,rim,tip)]));
     let compaction=select(.03,.115,tip)*lipSet(work);
     let change=max(0.,compaction+fold.z/rest.z)*.055;
     let r=normalize(vec3f(a.r.x+b.r.x,a.r.y+b.r.y-2.*stats[1328].x,0.));
     fold=vec4f(fold.xyz-rest.z*change*(vec3f(0,0,1)+select(.1,.95,tip)*r),min(1.,fold.w+change*3.));
    }
   }
   let membrane=diaphragm(a.wall.w)&&diaphragm(b.wall.w);
   let poly=membrane&&u.p[7].z==0.;
   let metal=membrane&&u.p[7].z==3.;
   if(poly||metal){
    // A polymer hinge relaxes after yield. Formed foil work-hardens
    // and springs back elastically around its new stress-free shape.
    let limit=stats[1600].z*select(1.-.59*before,1.+3.*before,metal);
    let def=offset-old;
    let tangent=normalize(rest);
    let axial=tangent*dot(def,tangent);
    let L=max(length(rest),1.e-9);
    let normalTurn=length((basis(i)-basis(idx))*tangent);
    let curvature=.5*stats[1600].x*max(normalTurn,length(def-axial)/L)/L;
    let amount=length(vec2f(length(rest+def)/L-1.,curvature));
    let onset=limit*soften*u.p[46].x;
    let flow= .17*max(0.,amount-onset)/max(amount,1e-9);
    let shift=def*flow;
    fold=vec4f(old+shift,min(1.,before+length(shift)/(.34*length(rest))));
   }else if(a.wall.w>20.&&u.p[16].w>.5){
    // Formed aluminum diaphragm and integral center share a single
    // elastic-plastic sheet. No pulp crease or white paper hinge.
    let strainAxis=normalize(rest);
    let extension=strainAxis*(length(dx)-length(rest));
    fold=creaseUpdate(rest,extension,old,before,.038*u.p[46].x);
   }else if(mat%20u==12u||u32(b.wall.w)%20u==12u){
    fold=shellCrease(rest,offset,old,before,.5*stats[1601u+6u*unitIndex].x,.078*soften*u.p[46].x);
   }
   if(mat==1u&&neighbor==1u&&stockPaper(a.wall.w)){
    // Meridional bending is carried by three-point hinges below.
    // Do not plastically shear every spoke passing through a fold.
    let hoopEdge=abs(rest.z)<1.e-8;
    let unload=dot(offset-old,old)<0.;
    let flexYield=select(.041,.16,unload)*soften*u.p[46].x;
    fold=select(vec4f(old,before),creaseUpdate(rest,offset,old,before,flexYield),hoopEdge);
    // A crease rotates the preferred tangent. It cannot grow new fibre.
    let r=rest+fold.xyz;
    fold=vec4f(r*min(1.,length(rest)/max(length(r),1.e-9))-rest,fold.w);
   }
   if(pleat){
    let axis=normalize(rest);
    let bend=offset-axis*dot(offset,axis);
    let hingeSet=creaseUpdate(rest,bend,old,before,.17*soften*u.p[46].x);
    // Rotate the preferred tangent without adding length to the fibre.
    fold=vec4f(normalize(rest+hingeSet.xyz)*length(rest)-rest,hingeSet.w);
   }
   if(any(fold.xyz!=old)){
    for(var z=0u;z<4u;z++){atomicStore(&grid[at+z],bitcast<u32>(fold[z]));}
   }
   rest+=fold.xyz;folded=max(folded,fold.w);
   let localDamage=select(max(fold.w,max(state.v.w,s[idx].v.w)),max(fold.w,min(state.v.w,s[idx].v.w)),mat==1u&&neighbor==1u&&stockPaper(a.wall.w));
   let hinge=select(select(1.-.94*smoothstep(0.,.10,localDamage),1.-.7*fold.w,kraft),1.,a.wall.w>20.&&u.p[16].w>.5);
   if(pulpBond){
    let support=membraneReserve*(1.-hinge);
    force+=e.a.z*soften*support*dir*max(0.,dist-e.b.z);
   }
   let retained=select(hinge,1.-fold.w*select(.66,.19,metal),poly||metal);
   if(pleat){k*=1.-.55*fold.w;}
   else{k*=retained*select(1.,soften,kraft||poly||metal);}
  }
  // Lattice shear plus axial stretch. Damp relative motion, never world position.
  let shear=select(select(.42,1.,role==5||role==6),.015,role==2||role==4);
  let stretch=dir*(dist-length(rest));
  var gain=1.;var damping=1.;
  if(roll){
   let rubber=u.p[16].z==1.;
   // Foam cell collapse and compaction vs elastomer strain hardening.
   let crush=max(0.,-strain);
   let foam=1.-.64*smoothstep(.04,.34,crush)+1.75*smoothstep(.55,.92,crush);
   let elastic=1.+1.15*smoothstep(.22,1.25,abs(strain));
   gain=select(foam,elastic,rubber)*clamp((230.-hot)/120.,.06,1.)*(1.-.8*charred);
   if(u.p[16].z>=2.){gain=(1.+.55*smoothstep(.12,.37,strain))*(1.-.9*charred);}
   // Cell walls straighten in tension. Limit the tangent increase to
   // the high-stretch region of bulk links, away from adhesive seams.
   if(mat==6u&&neighbor==6u){
    let taut=smoothstep(.55,1.85,strain);
    gain*=1.+select(2.1,.65,rubber)*taut;
    damping+=.42*taut;
   }
   if(pleat&&role==1){
    // Pulp buckles in compression but resists drawing out along the sheet.
    gain*=.55+2.45*smoothstep(-.05,.10,strain);
   }
   gain*=ageing;
   damping*=select(1.15,.92,rubber);
  }
  if(mat==11u&&neighbor==11u){gain=clamp((props.z+135.-hot)/135.,.08,1.)*(1.-.9*charred);}
  force+=k*gain*mix(stretch,select(stretch,dx-rotation*rest,oriented),shear)+dvLocal*e.b.x*damping;
 }

 }
 partialForce[tid]=vec4f(force,conduction);partialHeat[tid]=vec3f(watts,peak,folded);
 workgroupBarrier();
 if(i<arrayLength(&nodes)&&lane==0u){
  var acc=partialForce[tid];var heatFlow=partialHeat[tid];
  for(var k=1u;k<TEAM;k++){
   acc+=partialForce[tid+k];let t=partialHeat[tid+k];
   heatFlow=vec3f(heatFlow.x+t.x,max(heatFlow.yz,t.yz));
  }
  stats[836000u+2u*i]=acc;stats[836001u+2u*i]=vec4f(heatFlow,0.);
 }
}
// Fine pulp tracers use spare recorded point slots. The coarse material
// and all inertia stay on the shell. A broken bond emits once, never on
// successive frames of stretching. No random launch force is applied.
fn releaseFines(a:u32,b:u32,key:u32,surface:u32,metal:bool){
 let budget=fineCapacity();
 let wood=surface==31u&&!metal;
 let amount=select(3u,1u,wood||surface==2u);
 let start=atomicAdd(&grid[30061],amount);
 let used=start-atomicLoad(&grid[30065]);
 if(used>=budget){return;}
 let delta=s[b].p.xyz-s[a].p.xyz;
 let dv=s[b].v.xyz-s[a].v.xyz;
 let span=distance(nodes[a].r.xyz,nodes[b].r.xyz);
 let omega=cross(delta,dv)/max(1e-12,dot(delta,delta));
 for(var k=0u;k<amount&&used+k<budget;k++){
  let index=arrayLength(&s)-1u-(start+k)%budget;
  let salt=f32((key*127u+k*359u)%997u)/997.;
  let t=(f32(k)+.19+.62*salt)/f32(amount);
  let radius=clamp(span*(.044+.108*salt),.000085,.00088)*select(1.,.7,metal);
  let v=mix(s[a].v.xyz,s[b].v.xyz,t);
  let normal=normalize(omega+vec3f(.00001,.00002,.00003));
  // Store the source material above the fractional seed for replay.
  tmp[index]=State(vec4f(s[a].p.xyz+t*delta,6.283185*salt),
   vec4f(v,min(900.,length(omega))),vec4f(mix(s[a].th.x,s[b].th.x,t),normal),
   vec4f(0.,radius,f32(surface)+salt,select(select(-1.,-2.,metal),-4.,wood)));
 }
}
fn advanceFiber(slot:u32){
 let total=min(fineCapacity(),atomicLoad(&grid[30061]));
 if(slot>=total){return;}
 let i=arrayLength(&s)-1u-slot;
 var f=s[i];
 if(freshFine(slot)){f=tmp[i];}
 else if(f.life.w== -2.){f=chipStep(slot,f);}
 if(stats[180].x>0.){
  let reaction=takeProp(4096u+slot);
  f.v=vec4f(f.v.xyz+reaction.xyz*(dt*1.e6),f.v.w);
  f.th.x+=reaction.w*1000.;
 }
 f.life.x+=dt;let radius=f.life.y;let x=f.p.xyz;
 // Quadratic air drag using a thin fiber bundle areal mass. One-way
 // node collisions. Never inject tracer forces into the load-bearing mesh.
 var v=(f.v.xyz+dt*u.p[3].xyz)/(1.+dt*length(f.v.xyz)*(.7/select(.032+.11*fract(f.life.z),.62,f.life.w== -2.)));
 let reach=radius+u.p[47].y;let cell=u.p[40].x;
 let lo=vec3i(floor((x-reach)/cell));let hi=vec3i(floor((x+reach)/cell));
 for(var z=lo.z;z<=hi.z;z++){for(var y=lo.y;y<=hi.y;y++){for(var h=lo.x;h<=hi.x;h++){
  let key=vec3i(h,y,z);var handle=atomicLoad(&grid[hash(key)]);
  while(handle!=0u){
   let j=handle-1u;handle=atomicLoad(&grid[48000u+j]);
   let diff=x-s[j].p.xyz;let d=length(diff);
   if(d>=radius+nodes[j].range.z||d<1e-10||any(vec3i(floor(s[j].p.xyz/cell))!=key)){continue;}
   let n=diff/d;let rel=v-s[j].v.xyz;
   if(dot(rel,n)<0.){v+= -.18*rel-.93*dot(rel,n)*n;}
  }
 }}}
 var p=x+dt*v;
 let ground=radius-stats[1325].y;
 if(p.y<ground){
  p.y=ground;v=vec3f(v.x*.88,max(0.,-.16*v.y),v.z*.88);
  f.v.w*=.85;
 }
 f.p=vec4f(p,f.p.w+dt*f.v.w);f.v=vec4f(v,f.v.w/(1.+dt*9.));
 f.th.x+=(20.-f.th.x)*dt*8.;
 tmp[i]=f;
}
@compute @workgroup_size(128) fn integrate(@builtin(global_invocation_id) id:vec3u){
 let i=id.x;if(i>=arrayLength(&nodes)){advanceFiber(i-arrayLength(&nodes));return;}
 let a=nodes[i];var state=s[i];let x=state.p.xyz;let v=state.v.xyz;
 if(a.r.w==0.){tmp[i]=state;return;}
 let mat=u32(a.wall.w)%20u;
 let T=state.th.x;let heatDt=dt*u.p[44].x;
 let copper=mat==4u||mat==5u;
 let props=thermalStock(a.wall.w);
 let combustible=props.w>0.&&!(mat==3u&&immune(8u));
 let amps=select(0.,localCurrent(i),copper);
 var watts=faultHeat(i);
 if(mat==4u){let ohms=select(stats[4].x,u.p[0].z*(1.+.00393*(stats[1340].z-20.)),driveIndex(i)>0u);watts+=amps*amps*ohms*a.weight.w;}
 if(mat==5u){watts+=amps*amps*stats[12750u+ordinal(i)].x;}
 // Heat entering a woven patch through a wire first heats surface
 // yarns. Store excess surface temperature in the unused cloth th.w.
 // Relax the two layers analytically, conserving heat in both.
 let contactW=f32(bitcast<i32>(atomicExchange(&grid[30300u+i],0u)))*.00001;
 var ignitionT=T;
 if(mat==2u){
  let fraction=.16;
  let tempRise=heatDt*contactW*a.r.w/props.x;
  let excess=state.th.w+tempRise/fraction;
  let retained=excess*exp(-heatDt/.095);
  watts+=fraction*(excess-retained)*props.x/(a.r.w*max(heatDt,1e-10));
  state.th.w=retained;
  ignitionT=T+retained;
 }else{watts+=contactW;}
 var conduction=0.;
 var force=stats[0].z*panelArea(i);
 if(u.p[42].w==3.){force=dot(stats[31].xyz,regionLoads(i))*panelArea(i);}
 if(u.p[42].w==2.){force-=stats[1390].x*basis(i)[2]*a.weight.x;}
 if(mat==3u||mat==9u||mat==8u){force+=warpLoad(i);}
 if(mat==1u||mat==7u){force+=rollReaction(i,u32(a.wall.w)/20u);}
 if(mat==4u){force+=basis(i)*vec3f(u.p[1].y*a.weight.w,0.,0.);}
 if(mat==5u&&u.p[13].x!=0.){
  // The lead tug tool follows the driver when the cabinet is tilted.
  let rim=u32(stats[1330].w);
  let up=s[rim+12u].p.xyz-s[rim+36u].p.xyz;
  force+=up*(u.p[13].x/(96.*max(length(up),1.e-8)));
 }
 if(mat==11u){force+=u.p[13].y*panelArea(i);}
 if(mat==5u){force+=braidForce(i);}
 let bore=driveOffset(i)+u32(u.p[49].y);
 let drive=u.p[0].w;
 if(mat==4u){
  let field=stats[16000u+i];
  force+=field.xyz*(drive*amps-field.w);
  let plate=bore+(i-driveOffset(i)-u32(u.p[49].x))%48u;
  let speed=length(v-s[plate].v.xyz-cross(angular(plate).xyz,x-s[plate].p.xyz));
  let area=6.283185*stats[1620].w*.204*u.p[45].y/u.p[45].x;
  let inGap=coilOverlap(x,s[plate].p.xyz);
  watts-=gapWatts(i,plate)+(area*(10.+36.*sqrt(speed))+inGap*stats[29].w/u.p[45].x)*(T-20.);
 }
 if(i>=bore&&i<bore+48u){
  var reaction=vec3f(0.);
  for(var h=0u;h<24u;h++){let j=driveOffset(i)+u32(u.p[49].x)+(i-bore)+48u*h;let field=stats[16000u+j];reaction+=field.xyz*(drive*localCurrent(j)-field.w);watts+=gapWatts(j,i);}
  force-=reaction;
 }
 let unitIndex=u32(a.wall.w)/20u;
 if(unitIndex==u32(u.p[43].w)){
  let pullAxis=rimNormal(u32(stats[1330u+unitIndex].w));
  if(mat==7u){force+=pullAxis*u.p[43].y/96.;}
  if(mat==8u){force+=pullAxis*u.p[43].z/select(576.,48.,u32(a.wall.w)/20u>=driveCount());}
 }
 let internal=stats[836000u+2u*i];let exchangeData=stats[836001u+2u*i];
 force+=internal.xyz;conduction+=internal.w;watts+=exchangeData.x;
 let peak=exchangeData.y;let folded=exchangeData.z;
 {
  for(var d=0u;d<3u;d++){force[d]+=f32(bitcast<i32>(atomicExchange(&cuts[200000u+3u*i+d],0u)))*.0001;}
 }
 let drag=u.p[15];
 if(drag.w==f32(i)||drag.w== -2.){
  var weight=1.;var offset=vec3f(0);
  if(drag.w== -2.){weight=brush(i*4u+3u);offset=vec3f(brush(4u*i),brush(4u*i+1u),brush(4u*i+2u));}
  force+=handleForce(drag.xyz+offset-x,v,a.r.w,u.p[14].w,weight);
 }
 if(mat==3u||mat==4u||mat==5u||mat==8u){
  for(var z=0u;z<3u;z++){force[z]+=f32(bitcast<i32>(atomicExchange(&cuts[130000u+3u*i+z],0u)))*.00001;}
 }
 let contact=stats[360000u+i];
 force+=contact.xyz;conduction+=contact.w;
 state.th.y=min(1.,state.th.y+tmp[i].th.y);
 if(copper&&!immune(16u)){
  state.th.y=min(1.,state.th.y+f32(atomicExchange(&cuts[180000u+i],0u))*1.e-8);
 }
 var cp=props.x;
 if(u.p[48].z>0.&&mat==11u){
  for(var j=0u;j<3u;j++){
   let cfg=stats[1350u+j*3u];
   let sector=i-u32(cfg.x);
   let pole=i-u32(cfg.y);
   let load=stats[1344u+j];
   if(j+1u<driveCount()){continue;}
   if(sector<24u){
    force+=basis(u32(cfg.y)+sector)*stats[1385u+j].xyz*load.x;
    cp=385.;watts+=load.y;
   }
   if(pole<24u){force-=basis(i)*stats[1385u+j].xyz*load.x;}
  }
 }
 // Free convection elsewhere, effective exposed surface/mass coefficients.
 let cooling=select(select(.075,.016,mat==8u||mat==11u),0.,mat==4u);
 let ambient=select(20.,stats[1567].z,mat==11u&&stats[25].z>=8.);
 var rate=watts*a.r.w/cp+conduction-cooling*(T-ambient);
 if(u.p[17].x<0.){rate+=tipRate(x,s[u32(-u.p[17].x-1.)].p.xyz,.14*u.p[45].y,T,heatDt);}
 if(combustible){
  let burn=state.th.z;
  rate+=flameExposure(x-stats[285].xyz,u.p[3].xyz,stats[284].y,T,clamp(sqrt(u.p[45].y/.046),1.,2.25));
  // Pre-ignition thermal dose. A brief excursion near onset can leave
  // a scorched surface without enough pyrolysis for a sustained flame.
  let induction=smoothstep(props.w-15.,props.w+20.,ignitionT)*exp2(clamp((ignitionT-props.w)/18.,-6.,9.));
  state.th.y=min(1.,state.th.y+heatDt*induction);
  let activity=select(0.,burnRate(ignitionT,props.w,burn,state.life.x,stats[284].x,heatDt),state.th.y>=1.);
  state.th.z=min(1.,burn+heatDt*activity);
  state.life.x=activity;
  rate+=activity*730.;
  if(burn==0.&&activity>0.){atomicAdd(&grid[30007],1u);}
 }else{state.life.x=0.;}
 if(copper){
  if(!immune(16u)){state.th.y=clamp(state.th.y+heatDt*(exp2(clamp((T-180.)/10.,-30.,25.))/72000000.+smoothstep(245.,345.,T)*4.),0.,1.);}

 }
 rate-=select(1200.,185.,copper)*pow(max(0.,T-20.)/750.,4.);
 var impactHeat=0.;
 if(stats[180].x>0.){impactHeat=f32(bitcast<i32>(atomicExchange(&grid[2225100u+i],0u)))*1.e-7*a.r.w/cp;}
 state.th.x=clamp(T+heatDt*rate+impactHeat,min(20.,ambient),1800.);
 if(filmStock(mat)){
  // Effective fusion enthalpy depends on crystallinity. Approximate
  // 54 kJ/kg for formed film, stored separately from pyrolysis.
  let enthalpy=state.th.x+45.*state.life.y;
  state.life.y=clamp((enthalpy-254.)/45.,0.,1.);
  state.th.x=enthalpy-45.*state.life.y;
 }
 if(copper){
  // Copper latent heat expressed in equivalent kelvin (205 kJ/kg / cp).
  // Track the molten fraction separately from insulation and oxidation.
  let enthalpy=T+heatDt*rate+532.*state.th.w;
  state.th.w=clamp((enthalpy-1085.)/532.,0.,1.);
  state.th.x=clamp(enthalpy-532.*state.th.w,20.,1800.);
  if(state.th.w>0.&&state.th.w<1.){state.th.x=1085.;}
  state.life.y=select(state.th.w,0.,immune(select(1u,32u,mat==5u)));
 }
 state.life.z=min(1.,state.life.z+heatDt*max(0.,ignitionT-180.)*.002);
 var vel=v+dt*(force*a.r.w+u.p[3].xyz);
 // Support against the same plane shown by the renderer. Friction is capped
 // by the normal impulse, and nothing pins the cabinet to world space.
 let floorY= -stats[1325].y;
 if(x.y+dt*vel.y<floorY){
  let jump=max(0.,(floorY-x.y)/dt-vel.y);
  vel.y+=jump;
  vel-=vec3f(vel.x,0.,vel.z)*min(1.,jump*.46/max(.00001,length(vel.xz)));
 }
 if(copper){
  atomicMax(&grid[493990],bitcast<u32>(length(vel)*dt));
 }
 state.p=vec4f(x+dt*vel,peak);state.v=vec4f(vel,folded);
 tmp[i]=state;
}
// Each landing and its four winding samples are an independent
// backward Euler block. Transfer magnetic and contact impulses to the
// paper before its longitudinal, diagonal and hoop solves.
@compute @workgroup_size(48)
fn adhesion(@builtin(global_invocation_id) id:vec3u){
 if(id.x<32u){boltSolve(id.x);}
 if(id.x<144u){flangeSolve(id.x);}
 let local=id.x%288u;let shift=u32(stats[1650][id.x/288u]);
 let hub=shift+u32(u.p[36].z)+local;
 let first=shift+u32(u.p[49].x)+192u*(local/48u)+local%48u;
 let paper=tmp[hub].p.xyz;
 let rot=basis(hub);let spin=angular(hub);
 var total=vec3f(0);var weight=0.;
 var weights=vec4f(0);var errors=array<vec3f,4>();
 for(var t=0u;t<4u;t++){
  let j=first+48u*t;
  let link=links[u32(nodes[j].range.x)];
  if(atomicLoad(&cuts[u32(link.a.y)])!=0u){continue;}
  let xs=tmp[j].p.xyz-paper;
  let r=nodes[j].r.xyz-nodes[hub].r.xyz;
  let localRest=rot*r;
  let neutral=select(xs*length(r)/max(1.e-9,length(xs)),localRest,spin.w>.5);
  let error=xs-neutral;
  let strength=select(clamp((330.-max(tmp[j].th.x,tmp[hub].th.x))/120.,.15,1.),1.,immune(2u));
  // Effective cured resin shear modulus of 30 MPa across an
  // estimated 0.10 mm film, distributed over the bonded pack.
  let bondArea=6.283185*stats[1620].w/48.*(.204*u.p[45].y/24.);
  let packing=max(0.,length(r.xy)-.5*stats[1602].x);
  let compliant=1.e-4+packing*.23;
  let w=1./(nodes[j].r.w+compliant/(3.e7*bondArea*strength*dt*dt));
  weight+=w;total+=w*error;weights[t]=w;errors[t]=error;
 }
 let patchShift=total/(1./nodes[hub].r.w+weight);
 tmp[hub].p+=vec4f(patchShift,0.);tmp[hub].v+=vec4f(patchShift/dt,0.);
 for(var t=0u;t<4u;t++){
  let j=first+48u*t;
  let corr=(patchShift-errors[t])*weights[t]*nodes[j].r.w;
  tmp[j].p+=vec4f(corr,0.);tmp[j].v+=vec4f(corr/dt,0.);
 }
}
@compute @workgroup_size(128) fn commit(@builtin(global_invocation_id) id:vec3u){
 atomicStore(&grid[id.x],0u);
 if(stats[180].x>0.){
  atomicStore(&grid[2202000u+id.x],0u);
  if(id.x<3u){
   atomicStore(&grid[2225010u+id.x],0x7f7fffffu);
   atomicStore(&grid[2225013u+id.x],0u);
  }
  if(id.x==0u){
   stats[182]=vec4f(bitcast<f32>(atomicLoad(&grid[2225000])),bitcast<f32>(atomicLoad(&grid[2225001])),
     f32(atomicLoad(&grid[2225002])),f32(atomicLoad(&grid[2225003])));
   stats[183].x=bitcast<f32>(atomicLoad(&grid[2225004]));
  }
 }
 if(id.x<8192u){atomicStore(&grid[16384u+id.x],0u);}
 if(id.x==0u){atomicStore(&grid[30063],0u);}
 if(id.x>=arrayLength(&nodes)&&id.x>=15488u){publishFine(16383u-id.x);}
 clearStrands(id.x);
 if(id.x<arrayLength(&nodes)){
  let i=id.x;var solved=finishStrand(i);
  // integrate consumed the earlier force scratch. The rim sweep reuses
  // those words for paired impulses after the last wood substep.
  let kind=u32(nodes[i].wall.w)%20u;
  if((kind==7u||kind==10u||kind==11u)&&atomicExchange(&grid[2070000u+i],0u)!=0u){
   for(var d=0u;d<3u;d++){
    atomicStore(&grid[2086384u+3u*i+d],0u);
    atomicStore(&grid[2135536u+3u*i+d],0u);
    let impulse=bitcast<i32>(atomicExchange(&cuts[200000u+3u*i+d],0u));
    let dv=f32(impulse)*1.e-7*nodes[i].r.w;
    solved.v[d]+=dv;solved.p[d]+=dt*dv;
   }
  }
  s[i]=solved;
 }
 if(id.x==0u&&u.p[5].x>=0.){advanceProbe();}
 if(id.x==0u){stats[292].z=f32(atomicLoad(&grid[30000]));stats[292].w=f32(atomicLoad(&grid[30001]));}
}

// The thermal search also tests wire against face interiors, independently
// of rest-neighbor collision exclusions and of the state of adhesive links.
fn filmStock(mat:u32)->bool{
 return stats[1650].w>0.&&(mat==1u||mat==6u||mat==12u);
}
fn thermalStock(code:f32)->vec4f{
 let mat=u32(code)%20u;
 if(mat==17u){return vec4f(1450.,0.,0.,335.);}
 if(mat==18u){return vec4f(1050.,0.,0.,0.);}
 if(mat==19u){return vec4f(1250.,0.,0.,0.);}
 return select(u.p[19u+mat],u.p[18],u32(code)/20u>=driveCount()&&(mat==1u||mat==12u));
}
fn heatCapacity(i:u32)->f32{
 return thermalStock(nodes[i].wall.w).x/max(1.,nodes[i].r.w);
}
@compute @workgroup_size(128) fn exchange(@builtin(global_invocation_id) id:vec3u){
 let sub=id.x;
 let index=sub/16u;
 let gap=index>=u32(u.p[46].z);
 if(index>=u32(u.p[47].x)||(!gap&&(stats[9].w<30.||u.p[46].w==0.))){return;}
 let record=links[u32(u.p[46].y)+index];
 let face=vec3u(record.a.xyz);let cut=vec3u(record.b.xyz);
 if((atomicLoad(&cuts[cut.x])|atomicLoad(&cuts[cut.y])|atomicLoad(&cuts[cut.z]))!=0u){return;}
 let a=s[face.x];let b=s[face.y];let c=s[face.z];
 let origin=a.p.xyz;let p=b.p.xyz;let q=c.p.xyz;
 let ab=p-origin;let ac=q-origin;let crossN=cross(ab,ac);
 let area=length(crossN);if(area<1.e-11){return;}
 let normal=crossN/area;
 let size=select(sweepCell(),u.p[40].x,gap);
 let stopFace=gap&&record.a.w==255.;
 let reach=select(.001+u.p[45].y*.013,select(.007,.035,stopFace)*u.p[45].y,gap);
 let low=min(origin,min(p,q))-reach;let high=max(origin,max(p,q))+reach;
 if(!gap&&!nearStrand(low,high)){return;}
 let lo=vec3i(floor(low/size));let hi=vec3i(floor(high/size));
 if(any(hi-lo>vec3i(select(48,32,gap)))){return;}
 let cp=min(heatCapacity(face.x),min(heatCapacity(face.y),heatCapacity(face.z)));
 let dims=hi-lo+1;
 for(var t=i32(sub%16u);t<dims.x*dims.y*dims.z;t+=16){
  let key=lo+vec3i(t%dims.x,(t/dims.x)%dims.y,t/(dims.x*dims.y));
  let middle=(vec3f(key)+.5)*size;
  if(abs(dot(middle-origin,normal))>reach+.867*size){continue;}
 var next=atomicLoad(&grid[select(494000u,0u,gap)+hash(key)]);
  while(next!=0u){
   let i=next-1u;next=atomicLoad(&grid[select(514000u,48000u,gap)+i]);
   let material=nodes[i].wall.w%20.;
   if(material!=4.&&material!=5.&&!(gap&&material==3.)){continue;}
   let wire=s[i];
   if(any(vec3i(floor(wire.p.xyz/size))!=key)){continue;}
   let delta=wire.p.xyz-origin;
   let dist=abs(dot(normal,delta));if(dist>=reach){continue;}
   let u1=dot(cross(delta,ac),normal)/area;
   let u2=dot(cross(ab,delta),normal)/area;
   let w=vec3f(1.-u1-u2,u1,u2);
   if(any(w<vec3f(-.00001))){continue;}
   if(gap){
    let skin=select(nodes[i].range.z,.5*stats[1602].x,material==3.);
    // Opposite faces bound a 0.07 R plate. Within the front half of
    // the solid, keep the outward sign even on a deep impact.
    let separation=select(dist,-dot(normal,delta),stopFace);
    if(separation>=skin){continue;}
    let n=select(-normal,normal,!stopFace&&dot(normal,delta)>=0.);
    let rel=wire.v.xyz-(w.x*a.v.xyz+w.y*b.v.xyz+w.z*c.v.xyz);
    let vn=dot(n,rel);let slip=rel-vn*n;
    let inverse=nodes[i].r.w+dot(w*w,vec3f(nodes[face.x].r.w,nodes[face.y].r.w,nodes[face.z].r.w));
    // Unilateral penalty contact with normal damping.
    // The free paper edge yields through its thickness before it
    // loads the steel. Spread the impulse over the contact time.
    let paperStop=stopFace&&material==3.;
    let load=max(0.,(skin-separation)*select(7.5e8,6.5e8,paperStop)-19000.*vn)/inverse;
    // Accumulate dissipated normal impact work per mass (mJ/kg).
    // Project onto the motor axis to exclude sliding along the pole.
    if(load>0.&&vn< -.15&&material!=5.){
     let facing=max(0.,dot(n,basis(face.x)[2]));
     let loss=min(load,19000.*(-vn)/inverse)*(-vn)*dt*nodes[i].r.w*facing*facing;
     if(loss>0.&&atomicLoad(&cuts[250000u+i])<500000000u){
      let add=u32(min(1.e6,loss*1000.));
      let prior=atomicAdd(&cuts[250000u+i],add);
      if(material==3.&&i>=u32(u.p[49].x)-48u){atomicMax(&grid[30067],prior+add);}
     }
    }
    if(load>0.&&(material==4.||material==5.)&&wire.th.y>=1.){chassisContact(i,face.x);}
    // Tangential spring and Coulomb return. Retain elastic slip only on
    // uninterrupted contact with this triangle. A real loss of contact
    // erases stiction, including when the wire crosses a cut.
    let slot=(index-u32(u.p[46].z))*u32(u.p[50].y)+i-driveOffset(i)-u32(u.p[50].x);
    let history=friction[slot];
    let step=stats[3].w;
    let prior=select(vec3f(0.),history.xyz,history.w==step-1.&&step>1.);
    let elastic=prior-dot(prior,n)*n;
    let trial=elastic+slip*dt;
    let stiffness=2.6e8/inverse;
    let damp=5200./inverse;
    let trialForce=trial*stiffness+slip*damp;
    let sliding=length(trialForce)>u.p[50].z*load;
    let tangential=select(trialForce,trialForce*(u.p[50].w*load/max(1.e-10,length(trialForce))),sliding);
    let stored=select(trial,tangential/stiffness,sliding);
    friction[slot]=vec4f(stored,step);
    let dragPower=max(0.,dot(tangential,slip)-.5*stiffness*(dot(stored,stored)-dot(elastic,elastic))/dt);
    let reaction=load*n-tangential;
    if(load>0.){atomicAdd(&grid[select(30018u,30017u,sliding)],1u);}
    if(material!=3.&&sliding&&load>0.&&!immune(16u)){
     atomicAdd(&cuts[180000u+i],u32(round(min(1.,abrasion(i,load,length(slip)))*1.e8)));
    }
    for(var axis=0u;axis<3u;axis++){
     var total=0i;
     for(var h=0u;h<3u;h++){
      let f=i32(round(reaction[axis]*w[h]*1e5));total+=f;
      atomicSub(&cuts[130000u+3u*face[h]+axis],bitcast<u32>(f));
     }
     atomicAdd(&cuts[130000u+3u*i+axis],bitcast<u32>(total));
    }
    let heating=u32(round(dragPower*5.e4));
    atomicAdd(&grid[30300u+i],heating);
    for(var h=0u;h<3u;h++){atomicAdd(&grid[30300u+face[h]],u32(round(f32(heating)*w[h])));}
    atomicAdd(&grid[30008],u32(round(load*10000.)));
    continue;
   }
   // Interpolate the exposed contact temperature. The spider is
   // thicker than the paper gauge, with yarns standing proud.
   let cloth=record.a.w==12.;
   let hotSkin=vec3f(select(0.,a.th.w,a.life.w%20.==2.),select(0.,b.th.w,b.life.w%20.==2.),select(0.,c.th.w,c.life.w%20.==2.));
   let paper=dot(w,vec3f(a.th.x,b.th.x,c.th.x)+hotSkin);
   let foam=record.a.w==2.||record.a.w==10.||record.a.w==11.;
   let surface=max(0.,dist-select(select(0.,.00012,cloth),.006*u.p[45].y-.00006,foam));
   let power=wireHeat(wire.th.x,paper,surface,nodes[i].range.z,wire.th.y,min(cp*select(1.,.16,cloth),heatCapacity(i)),dt*u.p[44].x);
   exchangeHeat(30300u,i,face,w,power);
  }
 }
}

// One workgroup per physical strip. Keep the axial, bias and cone
// passes in their original order because they share endpoint velocities.
@compute @workgroup_size(64) fn tubeSolve(@builtin(local_invocation_index) lane:u32,@builtin(workgroup_id) g:vec3u){
 solveStrip(u32(u.p[46].y)-48u*u32(u.p[38].w)*driveCount()+48u*(g.x/48u)*u32(u.p[38].w)+g.x%48u,u32(u.p[38].w),lane);
}
@compute @workgroup_size(32) fn sheetSolve(@builtin(local_invocation_index) lane:u32,@builtin(workgroup_id) g:vec3u){
 solveStrip(u32(u.p[46].y)-48u*u32(u.p[38].w)*driveCount()-768u*(g.x/48u+1u)+g.x%48u,16u,lane);
}
@compute @workgroup_size(64) fn biasA(@builtin(local_invocation_index) lane:u32,@builtin(workgroup_id) g:vec3u){
 solveStrip(u32(u.p[38].y)+48u*(g.x/48u)*u32(u.p[38].w)+g.x%48u,u32(u.p[38].w),lane);
}
@compute @workgroup_size(64) fn biasB(@builtin(local_invocation_index) lane:u32,@builtin(workgroup_id) g:vec3u){
 solveStrip(u32(u.p[38].y)+48u*u32(u.p[38].w)*driveCount()+48u*(g.x/48u)*u32(u.p[38].w)+g.x%48u,u32(u.p[38].w),lane);
}
// Evaluate all strip elements concurrently. Only the block elimination
// depends on the velocity changes from earlier implicit passes.
@compute @workgroup_size(128) fn stripTerms(@builtin(global_invocation_id) gid:vec3u){
  let start=u32(u.p[38].y);
  let sheet=u32(u.p[38].x)+u32(u.p[38].z);
  let slot=start+gid.x;
  if(slot>=u32(u.p[46].y)){return;}
  let bias=slot<u32(u.p[38].x);
  if(!bias&&slot<sheet){return;}
  let isSheet=!bias&&slot<u32(u.p[46].y)-(48u*u32(u.p[38].w)*driveCount());
  let count=select(u32(u.p[38].w),16u,isSheet);
  let origin=select(select(u32(u.p[46].y)-(48u*u32(u.p[38].w)*driveCount()),start,bias),sheet,isSheet);
  let h=(slot-origin)/48u%count;
  let fiber=links[slot];
  let i=u32(fiber.a.x);let j=u32(fiber.a.y);
  let live=atomicLoad(&cuts[u32(fiber.a.z)])==0u;
  let left=h>0u&&atomicLoad(&cuts[u32(links[slot-48u].a.z)])==0u;
  let right=h+1u<count&&atomicLoad(&cuts[u32(links[slot+48u].a.z)])==0u;
  let at=u32(fiber.a.w);
  let d=s[j].p.xyz-s[i].p.xyz;
  let rest=nodes[j].r.xyz-nodes[i].r.xyz+vec3f(bitcast<f32>(atomicLoad(&grid[at])),bitcast<f32>(atomicLoad(&grid[at+1u])),bitcast<f32>(atomicLoad(&grid[at+2u])));
  let curl=bitcast<f32>(atomicLoad(&grid[at+3u]));
  let scar=select(max(s[i].v.w,s[j].v.w),0.,u32(nodes[i].wall.w)%20u==1u&&stockPaper(nodes[i].wall.w));
  let foil=diaphragm(nodes[i].wall.w)&&u.p[7].z==3.;
  let poly=diaphragm(nodes[i].wall.w)&&u.p[7].z==0.;
  let alloy=foil||(nodes[i].wall.w>20.&&u.p[16].w>.5);
  let hinge=select(1.,1.-.86*smoothstep(.025,.16,scar),isSheet&&!alloy&&!poly);
  // Creasing a wound paper tube releases bending resistance. Continuous
  // fibers still carry tension around and along the remaining plies.
  let tube=nodes[i].wall.w%20.==3.||nodes[j].wall.w%20.==3.;
  let loss=select(select(.985,.22,alloy),.35,tube||poly);
  let originalSpan=length(nodes[j].r.xyz-nodes[i].r.xyz);
  let taut=select(0.,pulpTension(nodes[i].wall.w,length(d)/max(1.e-9,originalSpan)-1.),isSheet);
  let k=mix(hinge*(1.-loss*curl),1.,taut)*fiber.b.x*(1.-.95*max(s[j].th.z,s[i].th.z));
  // Estimate local tilt from adjacent unbroken fibers. Only changes
  // of tangent across the span are resisted by paper bending.
  var tangent=vec3f(0.);var weight=0.;
  if(h>0u&&left){
   let p=s[i].p.xyz-s[u32(links[slot-48u].a.x)].p.xyz;
   tangent+=p/max(length(p),1.e-8);weight+=1.;
  }
  if(h+1u<count&&right){
   let p=s[u32(links[slot+48u].a.y)].p.xyz-s[j].p.xyz;
   tangent+=p/max(length(p),1.e-8);weight+=1.;
  }
  let dir=mix(d/max(length(d),1e-8),tangent/max(1.,weight),select(0.,.7*(1.-.55*curl),weight>0.));
  var bend=d-dir*(length(rest)/max(1.e-6,length(dir)));
  if(isSheet||bias){
   let w=angular(i)+angular(j);
   let restWorld=(basis(i)+basis(j))*rest;
   let lengthError=d*(1.-mix(length(rest),originalSpan,taut)/max(1.e-8,length(d)));
   bend=lengthError;
   if(!bias&&w.w>0.&&length(restWorld)>1.e-9){
    let shape=normalize(restWorld)*length(rest);
    bend=mix(lengthError,d-shape-dt*cross(w.xyz/w.w,shape),(.16+.16*hinge)*(1.-taut*(1.-hinge)));
   }
  }
  let coupling=select(0.,-nodes[i].r.w,h>0u&&left&&live);
  let director=normalize(select(dir,d,isSheet||bias)+vec3f(1e-14));
  // Keep the true in-plane stiffness. A thin shell resists transverse
  // distortion through bending, proportional to E*t^3, not E*t.
  let plate=nodes[i].wall.w>=20.&&u.p[16].w>.5;
  let glass=nodes[i].wall.w==1.&&u.p[7].z==2.;
  let section=stats[1600u+6u*(u32(nodes[i].wall.w)/20u)+select(0u,1u,u32(nodes[i].wall.w)%20u==12u)];
  let bendingLimit=(nodes[i].r.w+nodes[j].r.w)*k*dt*dt;
  var ratio=select(select(25.,38.,isSheet),500.,bias);
  if(isSheet){
   let slender=dot(rest,rest)/(section.x*section.x);
   ratio=select(clamp(.5*slender,8.,300.),max(2.*bendingLimit,3.*slender),plate||glass||foil);
  }
  if(isSheet&&u32(nodes[i].wall.w)%20u==1u&&stockPaper(nodes[i].wall.w)){ratio*=1.+18.*smoothstep(.025,.16,max(s[i].v.w,s[j].v.w));}
  if(isSheet&&plate){ratio=clamp(1.5*dot(rest,rest)/(section.x*section.x),8.,800.);}
  ratio*=1.+taut*(1.-hinge)*24.;
  let compliance=(identity3*ratio-outer(director,director)*(ratio-1.))*(1./(k*dt*dt));
  let addr=301000u+4u*gid.x;
  let diag=identity3*(nodes[i].r.w+nodes[j].r.w)+compliance;
  stats[addr]=vec4f(diag[0],coupling);
  stats[addr+1u]=vec4f(diag[1],f32(i));
  stats[addr+2u]=vec4f(diag[2],f32(j));
  stats[addr+3u]=vec4f(bend/dt,select(0.,1.,live));
}
// Parallel cyclic reduction of the block-tridiagonal backward Euler
// equations. Each normalized row eliminates both neighbors at a distance
// that doubles per pass. A broken connection has zero coupling.
var<workgroup> lower:array<mat3x3f,64>;
var<workgroup> upper:array<mat3x3f,64>;
var<workgroup> loadRow:array<vec3f,64>;
fn invertBlock(m:mat3x3f)->mat3x3f{
 let c=cof(m);
 return transpose(c)*(1./max(1.e-12,determinant(m)));
}
fn solveStrip(start:u32,count:u32,h:u32){
 let addr=301000u+4u*(start-u32(u.p[38].y)+min(h,count-1u)*48u);
 let x=stats[addr];let y=stats[addr+1u];let z=stats[addr+2u];let term=stats[addr+3u];
 let i=u32(y.w);let j=u32(z.w);
 if(h<count){
  let want=select(vec3f(0.),tmp[i].v.xyz-tmp[j].v.xyz-term.xyz,term.w>0.);
  let inv=invertBlock(mat3x3f(x.xyz,y.xyz,z.xyz));
  lower[h]=inv*x.w;
  upper[h]=inv*select(0.,stats[addr+192u].w,h+1u<count);
  loadRow[h]=inv*want;
 }
 storageBarrier();
 for(var step=1u;step<count;step*=2u){
  workgroupBarrier();
  var mid=identity3;var left=mat3x3f();var right=mat3x3f();var v=loadRow[h];
  if(h<count&&h>=step){
   let l=lower[h];mid-=l*upper[h-step];
   left=l*lower[h-step]*(-1.);v-=l*loadRow[h-step];
  }
  if(h+step<count){
   let r=upper[h];mid-=r*lower[h+step];
   right=r*upper[h+step]*(-1.);v-=r*loadRow[h+step];
  }
  workgroupBarrier();
  if(h<count){
   let inv=invertBlock(mid);
   lower[h]=inv*left;upper[h]=inv*right;loadRow[h]=inv*v;
  }
 }
 workgroupBarrier();
 if(h<count){
  let p=loadRow[h];
  let dv=(p-select(vec3f(0.),loadRow[h+1u],h+1u<count))*nodes[j].r.w;
  tmp[j].v+=vec4f(dv,0.);tmp[j].p+=vec4f(dt*dv,0.);
  if(h==0u){
   let di= -p*nodes[i].r.w;
   tmp[i].v+=vec4f(di,0.);tmp[i].p+=vec4f(dt*di,0.);
  }
 }
}

var<workgroup> localForces:array<vec4f,128>;
var<workgroup> localWear:array<f32,128>;
@compute @workgroup_size(128) fn collide(@builtin(global_invocation_id) idx:vec3u,@builtin(local_invocation_index) tid:u32){
 if(idx.x<768u){findChip(idx.x);}
 let i=idx.x/8u;
 let lane=idx.x%8u;
 var force=vec3f(0.);var conduction=0.;var wear=0.;
 if(i<arrayLength(&nodes)){
 let a=nodes[i];let state=s[i];let x=state.p.xyz;let v=state.v.xyz;
 let mat=u32(a.wall.w)%20u;let copper=mat==4u||mat==5u;let T=state.th.x;
 // Only visit cells intersecting the search box for the largest possible neighbor.
 let reach=a.range.z+u.p[47].y;
 let lo=vec3i(floor((x-reach)/u.p[40].x));let hi=vec3i(floor((x+reach)/u.p[40].x));
 let dims=hi-lo+1;
 for(var slot=i32(lane);slot<dims.x*dims.y*dims.z;slot+=8){
  let key=lo+vec3i(slot%dims.x,(slot/dims.x)%dims.y,slot/(dims.x*dims.y));
  var next=atomicLoad(&grid[hash(key)]);
  while(next!=0u){
   let j=next-1u;next=atomicLoad(&grid[48000u+j]);
   if(i==j){continue;}
   let dx=x-s[j].p.xyz;let r=a.range.z+nodes[j].range.z;
   if(dot(dx,dx)>=r*r||any(vec3i(floor(s[j].p.xyz/u.p[40].x))!=key)){continue;}
   let peerMat=u32(nodes[j].wall.w)%20u;
   if((mat==8u&&peerMat>=3u&&peerMat<=5u)||(mat>=3u&&mat<=5u&&peerMat==8u)){continue;}
   if(distance(a.r.xyz,nodes[j].r.xyz)<r*1.01){continue;}
   let d=max(length(dx),1e-9);let dir=dx/d;
   let dv=v-s[j].v.xyz;let vn=dot(dir,dv);
   let m=1./(a.r.w+nodes[j].r.w);
   // Preserve damping per collision sample. Bound the penalty by the
   // wider sample interval so the kick cannot grow with its duration.
   let impulse=m*max(0.,(r-d)*(3.e8/contactStride())-vn*9000.);
   let tan=dv-dir*vn;
   force+=dir*impulse-tan*min(.34*impulse/max(length(tan),1e-6),m*6000.);
   let slip=length(tan);
   if(copper&&!immune(16u)){wear+=abrasion(i,impulse,slip);}
   let other=u32(nodes[j].wall.w)%20u;
   let otherCu=other==4u||other==5u;
   if(copper&&state.th.y>=1.&&impulse>0.){
    if(otherCu&&s[j].th.y>=1.&&i<j){shortPair(i,j);}
    if(other==7u||other==8u||other==9u||other==10u||other==16u){chassisContact(i,j);}
   }
   let sheet=mat==1u||mat==2u||mat==3u||mat==12u;
   let otherSheet=other==1u||other==2u||other==3u||other==12u;
   if(!(copper&&otherSheet||otherCu&&sheet)){conduction+=min(1.,a.r.w/max(1e-7,nodes[j].r.w))*(s[j].th.x-T)*1.5;}
   if(i<j){atomicAdd(&grid[30001],1u);}
  }
 }

 }
 localForces[tid]=vec4f(force,conduction);
 localWear[tid]=wear;workgroupBarrier();
 if(lane==0u&&i<arrayLength(&nodes)){
  var total=vec4f(0.);var damage=0.;
  for(var k=0u;k<8u;k++){total+=localForces[tid+k];damage+=localWear[tid+k];}
  stats[360000u+i]=vec4f(total.xyz,total.w*contactStride());tmp[i].th.y=damage;
 }
}

// Backward Euler circumferential tension. Each edge shares an impulse
// with both neighboring fibers. A severed span transfers zero impulse.
@compute @workgroup_size(48) fn hoopSolve(@builtin(workgroup_id) group:vec3u,@builtin(local_invocation_index) t:u32,@builtin(global_invocation_id) gid:vec3u){
 let e=links[u32(u.p[38].x)+gid.x];
 let i=u32(e.a.x);let j=u32(e.a.y);let at=u32(e.a.w);
 let intact=e.b.y!=2.&&atomicLoad(&cuts[u32(e.a.z)])==0u;
 let cloth=at==0u&&e.b.y==0.;
 var rest=nodes[j].r.xyz-nodes[i].r.xyz;
 var curl=0.;
 if(at>0u){
  rest+=vec3f(bitcast<f32>(atomicLoad(&grid[at])),bitcast<f32>(atomicLoad(&grid[at+1u])),bitcast<f32>(atomicLoad(&grid[at+2u])));
  curl=bitcast<f32>(atomicLoad(&grid[at+3u]));
 }
 if(e.b.y==3.&&i>j){rest=2.*(nodes[j].r.xyz-nodes[i].r.xyz)-rest;}
 let dx=s[j].p.xyz-s[i].p.xyz;
 let axis=dx/max(1e-9,length(dx));
 let w=nodes[i].r.w;let v=nodes[j].r.w;
 let scar=select(max(s[i].v.w,s[j].v.w),0.,u32(nodes[i].wall.w)%20u==1u&&stockPaper(nodes[i].wall.w));
 let foil=diaphragm(nodes[i].wall.w)&&u.p[7].z==3.;
  let poly=diaphragm(nodes[i].wall.w)&&u.p[7].z==0.;
  let alloy=foil||(nodes[i].wall.w>20.&&u.p[16].w>.5);
 let hinge=select(1.-.98*smoothstep(0.,.10,max(curl,scar)),1.,nodes[i].wall.w%20.==3.||alloy||poly);
 let k=select(hinge,u.p[37].z,cloth)*e.b.x*(1.-select(select(.998,.22,alloy),.35,nodes[i].wall.w%20.==3.||poly)*curl)*(1.-.97*max(s[i].th.z,s[j].th.z));
 let rel=tmp[i].v.xyz-tmp[j].v.xyz;
 let originalSpan=distance(nodes[i].r.xyz,nodes[j].r.xyz);
 let taut=pulpTension(nodes[i].wall.w,length(dx)/max(1e-9,originalSpan)-1.);
 let axial=dot(rel,axis)-(length(dx)-mix(length(rest),originalSpan,taut))/dt;
 let axialK=mix(k,e.b.x*(1.-.97*max(s[i].th.z,s[j].th.z)),taut);
 let inv=select(0.,1./(w+v+1./(axialK*dt*dt)),intact);
 // Resolve in-plane shear in the dome, where the narrow crown
 // elements become susceptible to short-wave transverse buckling.
 var transverse=vec3f(0.);var shear=0.;
 if((cloth||nodes[i].wall.w%20.==3.)&&intact){
  let world=(basis(i)+basis(j))*rest;
  let rot=angular(i)+angular(j);
  if(rot.w>0.&&length(world)>1.e-9){
   let shape=normalize(world)*length(rest);
   transverse=rel-(dx-shape)/dt+select(vec3f(0.),cross(rot.xyz/rot.w,shape),cloth);
   let ks=min(select(.17,.045,cloth)*k,1.22e9/(w+v));
   shear=1./(w+v+1./(ks*dt*dt));
  }
 }
 var dv=ringCorrection(t,w,v,axis,axial,inv,transverse,shear);
 if(e.b.y==3.){
  // Opposing lanes use one shared plastic rest length and cut flag.
  let correction=(length(dx)-length(rest))/dt-dot(rel,axis);
  let modulus=e.b.x*max(.01,1.-.68*curl);
  dv=select(vec3f(0.),axis*(correction*w/(w+v+1./(modulus*dt*dt))),intact);
 }
 // The former hoops are stored first, one workgroup per ring.
 if(group.x<u32(u.p[38].w)*driveCount()){
  // Resolve circumferential bending independently of edge extension.
  // An unsupported ring can ovalise without stretching its perimeter.
  // Each intact triplet exchanges impulses in the ratio 1 : -2 : 1.
  let left=(t+47u)%48u;let right=(t+1u)%48u;
  workgroupBarrier();
  impulse[t]=dv;
  workgroupBarrier();
  var rhs=vec3f(0.);var complianceInv=0.;
  if(intact){
   let prev=links[u32(u.p[38].x)+gid.x-t+left];
   let l=u32(prev.a.x);
   let spin=angular(i);
   if(atomicLoad(&cuts[u32(prev.a.z)])==0u&&spin.w>0.){
    let chord=nodes[l].r.xyz+nodes[j].r.xyz-2.*nodes[i].r.xyz;
    let natural=basis(i)*chord;
    let error=s[l].p.xyz+s[j].p.xyz-2.*s[i].p.xyz-natural;
    let rate=tmp[l].v.xyz+impulse[left]+tmp[j].v.xyz+impulse[right]-2.*(tmp[i].v.xyz+dv);
    let gauge=stats[1602].x;
    var flex=k*gauge*gauge/(12.*originalSpan*originalSpan);
    let start=driveOffset(i)+u32(u.p[36].z);
    if(i>=start&&i<start+288u){
     let first=driveOffset(i)+u32(u.p[49].x)+192u*((i-start)/48u)+t;
     let depth=max(0.,2.*(stats[1620].w-.237*u.p[45].y)-gauge);
     for(var turn=0u;turn<4u;turn++){
      let wire=first+48u*turn;
      let link=links[u32(nodes[wire].range.x)];
      if(atomicLoad(&cuts[u32(link.a.y)])==0u){
       let resin=clamp((330.-s[wire].th.x)/120.,0.,1.);
       flex+=resin*110.e9*stats[1620].x*depth*depth/(12.*originalSpan*originalSpan*originalSpan);
      }
     }
    }
    let inverse=nodes[l].r.w+4.*w+v;
    rhs=cross(spin.xyz,natural)-rate-error/dt;
    complianceInv=1./(inverse+1./max(1.e-12,flex*dt*dt));
   }
  }
  workgroupBarrier();
  impulse[t]=vec3f(0.);
  var moment=vec3f(0.);
  // Neighboring curvature constraints share three equal-pitch samples.
  // Relax the fourth-difference stencil to keep high modes dissipative.
  for(var n=0;n<12;n++){
   workgroupBarrier();
   let adj=4.*(impulse[left]+impulse[right])-impulse[(t+46u)%48u]-impulse[(t+2u)%48u];
   moment=mix(moment,(rhs+w*adj)*complianceInv,.34);
   workgroupBarrier();
   impulse[t]=moment;
  }
  workgroupBarrier();
  dv+=w*(impulse[left]+impulse[right]-2.*moment);
 }
 tmp[i].v+=vec4f(dv,0);tmp[i].p+=vec4f(dt*dv,0);
}

// Continuous point-versus-moving-triangle test. Trace the wire center
// against each inflated fiber face, correcting both bodies before commit.
@compute @workgroup_size(128) fn sweepWire(@builtin(global_invocation_id) g:vec3u){
 let index=g.x/8u;
 if(index>=u32(u.p[46].z)){return;}
 let record=links[u32(u.p[46].y)+index];
 let f=vec3u(record.a.xyz);let cut=vec3u(record.b.xyz);
 if((atomicLoad(&cuts[cut.x])|atomicLoad(&cuts[cut.y])|atomicLoad(&cuts[cut.z]))!=0u){return;}
 let foam=record.a.w==2.||record.a.w==11.||record.a.w==10.;
 let paper=select(.00006,.5*stats[1602].x,record.a.w==6.);
 // The formed film runs beneath the return wire. A foam-sized
 // collision skin preloads both glued traces before power is applied.
 let gauge=select(select(paper,.006*u.p[45].y,foam),.5*stats[1650].w,stats[1650].w>0.&&record.a.w!=6.);
 traceStrands(f,gauge,sweepCell(),.0066*u.p[45].y,g.x%8u);
}
fn strandRadius(i:u32)->f32{return nodes[i].range.z;}
fn countWireHit(){atomicAdd(&grid[30029],1u);}

fn embeddedStrand(i:u32,f:vec3u,w:vec3f,r:f32)->bool{return false;}

fn braidForce(i:u32)->vec3f{
 let shift=driveOffset(i);let root=shift+u32(select(u.p[36].x,u.p[36].y,i>=shift+u32(u.p[36].y)));
 var result=vec3f(0.);
 for(var mid=max(root+1u,i-1u);mid<=min(root+46u,i+1u);mid++){
  let id=u32(nodes[mid-1u].weight.w);
  if((atomicLoad(&cuts[id])|atomicLoad(&cuts[u32(nodes[mid].weight.w)]))!=0u){continue;}
  let a=s[mid-1u];let b=s[mid];let c=s[mid+1u];
  if(max(a.life.y,max(b.life.y,c.life.y))>.999){continue;}
  let e=b.p.xyz-a.p.xyz;let f=c.p.xyz-b.p.xyz;
  let l=max(.00020,length(e));let r=max(.00020,length(f));
  let t=e/l;let u1=f/r;
  let de=nodes[mid].r.xyz-nodes[mid-1u].r.xyz;
  let df=nodes[mid+1u].r.xyz-nodes[mid].r.xyz;
  let curve=u1-t;let rest=length(normalize(df)-normalize(de));
  let dv=b.v.xyz-a.v.xyz;let dw=c.v.xyz-b.v.xyz;
  let rate=(dw-u1*dot(dw,u1))/r-(dv-t*dot(dv,t))/l;
  let stiffness=min(select(42.,155.,mid>=root+15u)*min(1.,u.p[45].y/.04),9.e7/nodes[mid].r.w);
  // A short segment next to a long one amplifies angular velocity.
  // Bound the explicit viscous term by the shortest current lever arm
  // squared and the lightest of the three interacting masses.
  let invMass=max(nodes[mid-1u].r.w,max(nodes[mid].r.w,nodes[mid+1u].r.w));
  let damping=min(.012*length(de)*length(df),1200.*min(l*l,r*r)/invMass);
  let moment=stiffness*curve*(1.-rest/max(length(curve),.00001))*length(de)*length(df)+damping*rate;
  let left=(moment-t*dot(t,moment))/l;let right=(moment-u1*dot(u1,moment))/r;
  result+=select(select(-right,-left,i<mid),left+right,i==mid);
 }
 return result;
}

fn generateSignal(tick:f32,prior:f32,sample:u32)->vec2f{
 let drive=u.p[0];let seq=u.p[11];
 let beat=max(0.,tick-seq.y)/max(1.,seq.w*48.);
 var hz=drive.x;
 if(seq.x==1.){hz*=exp2(1.-2.*abs(2.*fract(beat/8.)-1.));}
 let phase=fract(prior+hz*dt);
 var signal=sin(6.2831853*phase);
 if(u.p[9].x==1.){signal=sign(.5-phase)*.7071068;}
 if(u.p[9].x==2.){signal=(1.-4.*abs(phase-.5))*1.224745;}
 if(u.p[9].x==3.){signal=(2.*phase-1.)*1.224745;}
 if(seq.x==2.){signal*=f32((u32(seq.z)>>(u32(beat)%8u))&1u)*exp(-3.*fract(beat));}
 if(u.p[14].z>.5){signal=u.pcm[sample/4u][sample%4u];}
 var volts=select(1.41421356*drive.y*signal,0.,u.p[9].y>.5);
 let amp=stats[1640];
 if(amp.x>0.){
  let eq=stats[1641];let prev=stats[1642];
  let low=mix(prev.x,volts,eq.x);
  let mid=mix(prev.y,volts,eq.y);
  let tone=low*amp.z+(mid-low)*eq.z+(volts-mid)*amp.w;
  let rail=amp.x/(1.+eq.w*prev.z);
  volts=select(rail*tanh(amp.y*tone/rail),0.,u.p[9].y>.5);
  let level=abs(volts)/amp.x;
  stats[1642]=vec4f(low,mid,mix(prev.z,level,select(.0002,.002,level>prev.z)),0.);
 }
 if(u.p[48].w>0.){volts=select(0.,u.p[48].w,tick<48.&&u.p[9].y<.5);}
 return vec2f(phase,volts);
}


// In-plane sheet loads. Each impulse acts on both endpoint masses.
fn diaphragm(tag:f32)->bool{
 return tag==1.||(tag==12.&&u.p[45].w>.5);
}
fn stockPaper(tag:f32)->bool{
 return select(u.p[7].z==1.,(u.p[16].w < .5),tag>20.);
}
var<workgroup> sheetPos:array<vec4f,432>;
var<workgroup> spokeK:array<mat3x3f,48>;
var<workgroup> spokeLoad:array<vec3f,48>;
var<workgroup> poleShift:vec3f;
@compute @workgroup_size(216) fn membraneSolve(@builtin(workgroup_id) g:vec3u,@builtin(local_invocation_index) lane:u32){
 let base=560000u+g.x*1728u;
 let dome=g.x%2u==1u;
 let count=select(432u,384u,dome);
 let stock=stats[1600u+6u*(g.x/2u)+g.x%2u];
 let start=u32(stats[base].x);
 var edge:array<vec4f,8>;
 var buckling:array<f32,8>;
 for(var j=0u;j<8u;j++){
  let e=stats[base+216u*j+lane];
  if(e.w>0.&&atomicLoad(&cuts[u32(e.z)])==0u){
   let i=u32(e.x);let k=u32(e.y);
   let damage=max(max(s[i].th.z,s[k].th.z),max(s[i].life.y,s[k].life.y));
   // Loosened fibre bundles near a crease offer a little take-up.
   let crease=smoothstep(.005,.1,select(max(s[i].v.w,s[k].v.w),min(s[i].v.w,s[k].v.w),stockPaper(nodes[i].wall.w)));
   // Crimped fibres engage as the sheet draws taut, especially
   // during a hard grab.
   let draw=distance(s[i].p.xyz,s[k].p.xyz)/e.w-1.;
   let tensile=select(1.,1.+3.*smoothstep(.004,.016,draw),!dome&&stockPaper(nodes[i].wall.w));
   // Compression is carried up to the Euler load of a meridian
   // strip. Use the unsupported slant length, not the mesh pitch.
   // A plastic hinge or charring reduces the local buckling load.
   if(dome){
    // Once the paper folds it can wrinkle under compression. Keep
    // the original tensile span, including across the diagonal ties.
    let width=length(nodes[start+1u].r.xyz-nodes[start].r.xyz);
    let D=stock.y*stock.x*stock.x/10.92;
    buckling[j]=dt*dt*9.869604*D*width/(e.w*e.w)*(1.-damage)*(1.-.98*crease);
   }else{
    let strip=start+lane%48u;
    let span=distance(nodes[strip].r.xyz,nodes[strip+384u].r.xyz);
    let width=distance(nodes[strip+192u].r.xyz,nodes[start+192u+(lane+1u)%48u].r.xyz);
    let D=stock.y*stock.x*stock.x/10.92;
    buckling[j]=dt*dt*9.869604*D*width/(span*span)*(1.-damage)*(1.-.97*crease);
   }
   edge[j]=vec4f(e.xy-f32(start),1./(dt*dt*stock.y*tensile*max(.02,1.-damage)*select(1.,clamp(stats[base+432u+lane%48u].w/e.w,1.,8.),dome&&j<2u)),e.w*(1.+select(min(.004,.25*stock.z)*crease,0.,dome)));
  }
 }
 for(var p=lane;p<count;p+=216u){
  sheetPos[p]=vec4f(tmp[start+p].p.xyz,nodes[start+p].r.w);
 }
 workgroupBarrier();
 // The rear carrier transfers load to two successive latitudes of
 // the diaphragm. Each landing can peel, leaving the other under load.
 if(!dome&&g.x/2u<driveCount()&&u.p[42].w==1.){
  for(var side=0u;side<2u;side++){
   for(var h=lane;h<192u;h+=216u){
    let desc=vec3u(stats[575500u+192u*(g.x/2u)+h].xyz);
    if(atomicLoad(&cuts[desc[1u+side]])!=0u){continue;}
    let c=h+48u*(h/48u+2u-side);let i=start+c;let j=desc.x;
    let footprint=sheetPos[c];let inv=nodes[j].r.w;
    let span=distance(nodes[i].r.xyz,nodes[j].r.xyz);
    let d=tmp[j].p.xyz-footprint.xyz;
    let lengthNow=max(length(d),1.e-9);
    let k=select(280000.,180000.,side==1u)*max(.01,1.-s[i].th.z);
    let impulse=(d/lengthNow)*(lengthNow-span)/(inv+footprint.w+1./(dt*dt*k));
    sheetPos[c]+=vec4f(footprint.w*impulse,0.);
    tmp[j].p-=vec4f(inv*impulse,0.);
    tmp[j].v-=vec4f(inv*impulse/dt,0.);
   }
   workgroupBarrier();storageBarrier();
  }
 }
 // Integrate the axial backing of the drawn metal dish implicitly.
 // Each lane owns one backing sector, serving up to three radial
 // patches. The support moves freely and reacts to the sum of loads.
 if(dome&&g.x>1u&&u.p[16].w>.5&&lane<145u){
  let baseBond=574000u+385u*(g.x/2u-1u);
  let first=select((lane/48u)*144u+lane%48u,384u,lane==144u);
  let backing=u32(stats[baseBond+first].x);
  let mass=nodes[backing].r.w;
  let old=tmp[backing].p.xyz;
  var shift=vec3f(0.);
  for(var h=first;h<select(min(first+144u,384u),385u,lane==144u);h+=48u){
   let e=stats[baseBond+h];
   if(atomicLoad(&cuts[u32(e.y)])!=0u){continue;}
   let point=start+h;
   let w=nodes[point].r.w;
   let diff=tmp[point].p.xyz-old-shift;
   let span=length(diff);
   let push=diff*((span-e.z)/(max(1.e-9,span)*(mass+w+1./(e.w*dt*dt))));
   shift+=mass*push;
   tmp[point].p-=vec4f(w*push,0.);tmp[point].v-=vec4f(w*push/dt,0.);
   if(h<384u){sheetPos[h]-=vec4f(w*push,0.);}
  }
  tmp[backing].p+=vec4f(shift,0.);tmp[backing].v+=vec4f(shift/dt,0.);
 }
 storageBarrier();
 // Resist local kinks on the narrow crown with a three-point
 // bending stencil. Each hinge shares the two actual hoop cut IDs.
 if(dome){
  let h=lane%48u;
  let c=336u+h;
  let l=336u+(h+47u)%48u;let r=336u+(h+1u)%48u;
  let cutL=u32(stats[base+216u*(l%2u)+l/2u].z);
  let cutR=u32(stats[base+216u*(c%2u)+c/2u].z);
  let enabled=lane<48u&&atomicLoad(&cuts[cutL])==0u&&atomicLoad(&cuts[cutR])==0u;
  let rest=nodes[start+l].r.xyz+nodes[start+r].r.xyz-2.*nodes[start+c].r.xyz;
  let shape=basis(start+c)*rest;
  let span=distance(nodes[start+c].r.xyz,nodes[start+r].r.xyz);
  let k=stock.y*stock.x*stock.x/(10.92*span*span)*max(.01,1.-s[start+c].th.z);
  for(var j=0u;j<3u;j++){
   workgroupBarrier();
   if(enabled&&h%3u==j){
    let a=sheetPos[l];let b=sheetPos[c];let d=sheetPos[r];
    let impulse=(a.xyz+d.xyz-2.*b.xyz-shape)/(a.w+4.*b.w+d.w+1./(dt*dt*k));
    sheetPos[l]-=vec4f(impulse*a.w,0.);
    sheetPos[c]+=vec4f(impulse*(2.*b.w),0.);
    sheetPos[r]-=vec4f(impulse*d.w,0.);
   }
  }
 }
 // Paper folds about the local hoop. The signed rest bend lives at
 // the vertex, so neighboring rings retain their plate stiffness.
 if(!dome&&stockPaper(nodes[start].wall.w)){
  for(var color=0u;color<3u;color++){
   workgroupBarrier();
   let row=1u+color+3u*(lane/48u);
   let h=lane%48u;
   if(row<8u){
    let c=row*48u+h;let i=start+c;
    let L=base+216u*(2u+(row-1u)%2u)+48u*((row-1u)/2u)+h;
    let R=base+216u*(2u+row%2u)+48u*(row/2u)+h;
    if(atomicLoad(&cuts[u32(stats[L].z)])==0u&&atomicLoad(&cuts[u32(stats[R].z)])==0u){
     let a=sheetPos[c-48u];let b=sheetPos[c];let d=sheetPos[c+48u];
     let j=start+row*48u+(h+1u)%48u;
     let hoop=s[j].p.xyz-s[i].p.xyz;
     let n=cross(s[i+48u].p.xyz-s[i-48u].p.xyz,hoop);
     let normal=n/max(length(n),1.e-12);
     let lo=stats[L].w;let hi=stats[R].w;let span=.5*(lo+hi);
     let curvature=dot(normal,(s[i+48u].p.xyz-s[i].p.xyz)/hi-(s[i].p.xyz-s[i-48u].p.xyz)/lo);
     let addr=572000u+432u*(g.x/2u)+c;
     let p0=nodes[i].r.xyz;
     let left=p0-nodes[i-48u].r.xyz;let right=nodes[i+48u].r.xyz-p0;
     let initial=dot(normalize(cross(left+right,nodes[j].r.xyz-p0)),right/hi-left/lo);
     let old=stats[addr].x+initial;
     let scar=stats[addr].y;
     let adjacent=max(s[i-48u].th.w,s[i+48u].th.w);
     let soft=smoothstep(.015,.22,scar);
     // A crush zone in the fibre stock is narrower than a mesh cell.
     // The damaged ends of a fold concentrate moment along the hoop.
     let side=max(s[j].th.w,s[start+row*48u+(h+47u)%48u].th.w);
     // Formed bends concentrate load at the change of slope.
     // Smooth, initially straight spans have a wider elastic range.
     let concentration=smoothstep(.008,.060,abs(initial));
     let onset=stock.z*mix(min(1.95,span/stock.x),clamp(.021*span/stock.x,.16,.27),concentration)*u.p[46].x*(1.-.42*soft)*(1.+14.*adjacent)*(1.-.58*smoothstep(.001,.04,side));
     let change=curvature-old;
     let reverse=(old-initial)*change<0.;
     let setAngle=old+.12*sign(change)*max(0.,abs(change)-onset*select(1.,3.,reverse));
     stats[addr].x=setAngle-initial;
     stats[addr].y=min(1.,scar+abs(setAngle-old)/.038);
     // Keep hoop slip on the individual link. Only radial bending
     // leaves a persistent circumferential witness on the surface.
     tmp[i].th.w=stats[addr].y; // material-specific scalar saved in bakes
     tmp[i].v.w=max(tmp[i].v.w,stats[addr].y);
     let width=distance(nodes[i].r.xyz,nodes[j].r.xyz);
     let k=stock.y*stock.x*stock.x*width/(10.92*span*span*span)*(1.-.24*soft)*max(.02,1.-s[i].th.z);
     let x=span/lo;let z=span/hi;let y=-x-z;
     let error=dot(normal,x*(a.xyz-b.xyz)+z*(d.xyz-b.xyz))-span*setAngle;
     let push=normal*error/(a.w*x*x+b.w*y*y+d.w*z*z+1./(dt*dt*k));
     sheetPos[c-48u]-=vec4f(push*(a.w*x),0.);
     sheetPos[c]-=vec4f(push*(b.w*y),0.);
     sheetPos[c+48u]-=vec4f(push*(d.w*z),0.);
    }
   }
  }
 }
 var tension:array<f32,8>;
 for(var iter=0u;iter<iterations(select(select(13u,28u,dome&&(u.p[5].x==0.||u.p[15].w>=0.)),select(19u,40u,u.p[15].w>=0.&&u.p[14].w>50000.),!dome&&stockPaper(nodes[start].wall.w)),6u);iter++){
  for(var j=0u;j<8u;j++){
   workgroupBarrier();
   let h=select(j,7u-j,iter%2u==1u);
   let link=edge[h];
   if(link.w>0.){
    let i=u32(link.x);let k=u32(link.y);
    let a=sheetPos[i];let b=sheetPos[k];
    let d=b.xyz-a.xyz;let span=length(d);
    let step=(span-link.w-link.z*tension[h])/(a.w+b.w+link.z);
    let delta=select(max(-tension[h]-buckling[h],step),step,(dome&&g.x==1u&&u.p[45].w>.5)||(g.x>1u&&u.p[16].w>.5));
    tension[h]+=delta;
    let correction=d*(delta/max(span,1.e-9));
    sheetPos[i]=a+vec4f(a.w*correction,0.);
    sheetPos[k]=b-vec4f(b.w*correction,0.);
   }
  }
 }
 workgroupBarrier();
 // Condense the 48 spokes into a 3x3 system at the pole. Each
 // intact arm returns the opposite impulse to its own patch.
 if(dome){
  let pole=start+384u;
  let tip=start+336u+lane;
  var pull=vec3f(0.);
  var block=mat3x3f();
  workgroupBarrier();
  if(lane<48u){
   let span=distance(nodes[tip].r.xyz,nodes[pole].r.xyz);
   let d=sheetPos[336u+lane].xyz-tmp[pole].p.xyz;
   let n=d/max(length(d),1.e-10);
   let live=atomicLoad(&cuts[u32(stats[571000u+48u*(g.x/2u)+lane].x)])==0u;
   let k=stock.y*.131*max(.02,1.-max(s[tip].th.z,s[pole].th.z));
   let w=select(0.,1./(nodes[tip].r.w+1./(dt*dt*k)),live);
   let t=basis(tip)*(nodes[tip].r.xyz-nodes[pole].r.xyz);
   let rest=t;
   let kb=min(k*clamp(3.*stock.x*stock.x/(span*span),.002,.24),.18/(dt*dt*nodes[tip].r.w));
   let lateral=select(0.,1./(nodes[tip].r.w+1./(dt*dt*kb)),live&&length(t)>1.e-9);
   let proj=outer(n,n);
   block=proj*w+(identity3-proj)*lateral;
   pull=n*(w*(length(d)-span))+lateral*((identity3-proj)*(d-rest));
   spokeK[lane]=block;spokeLoad[lane]=pull;
  }
  storageBarrier();
  for(var step=24u;step>1u;step/=2u){
   workgroupBarrier();
   if(lane<step){
    spokeK[lane]+=spokeK[lane+step];spokeLoad[lane]+=spokeLoad[lane+step];
   }
  }
  workgroupBarrier();
  if(lane==0u){
   let diag=identity3*(1./nodes[pole].r.w)+spokeK[0]+spokeK[1]+spokeK[2];
   let scale=nodes[pole].r.w;
   poleShift=invertBlock(diag*scale)*((spokeLoad[0]+spokeLoad[1]+spokeLoad[2])*scale);
   tmp[pole].p+=vec4f(poleShift,0.);tmp[pole].v+=vec4f(poleShift/dt,0.);
  }
  workgroupBarrier();
  if(lane<48u){
   sheetPos[336u+lane]+=vec4f((block*poleShift-pull)*nodes[tip].r.w,0.);
  }
 }
 workgroupBarrier();
 for(var p=lane;p<count;p+=216u){
  let i=start+p;let delta=sheetPos[p].xyz-tmp[i].p.xyz;
  tmp[i].p+=vec4f(delta,0.);tmp[i].v+=vec4f(delta/dt,0.);
 }
}

// A continuous formed dish transfers moment across the neck. Integrate
// the bending energy of radial strips in a moving local frame. Each
// strip owns its three-point stencils and all reactions stay on it.
@compute @workgroup_size(48) fn dishBend(@builtin(workgroup_id) group:vec3u,@builtin(local_invocation_index) h:u32){
 let unit=group.x;
 let base=u32(u.p[38].x)+u32(u.p[38].z)+unit*768u+h;
 var pos:array<vec4f,17>;
 var ids:array<u32,17>;
 var normals:array<vec3f,15>;
 var terms:array<vec4f,15>;
 var multipliers:array<f32,15>;
 for(var j=0u;j<17u;j++){
  let link=links[base+48u*min(15u,j)];
  let i=u32(select(link.a.x,link.a.y,j==16u));
  ids[j]=i;
  pos[j]=vec4f(tmp[i].p.xyz,nodes[i].r.w);
 }
 for(var j=0u;j<15u;j++){
  // Pulp has a separate plastic hinge solve. Formed foil and polymer
  // need elastic curvature along the cone as well as on the dome.
  if(unit<driveCount()&&j>=8u&&u.p[7].z==1.){continue;}
  let first=base+48u*j;
  if(atomicLoad(&cuts[u32(links[first].a.z)])!=0u||atomicLoad(&cuts[u32(links[first+48u].a.z)])!=0u){continue;}
  let l=ids[j];let i=ids[j+1u];let r=ids[j+2u];
  let next=i-h+(h+1u)%48u;
  let A=nodes[i].r.xyz-nodes[l].r.xyz;let B=nodes[r].r.xyz-nodes[i].r.xyz;
  let width=nodes[next].r.xyz-nodes[i].r.xyz;
  let L=.5*(length(A)+length(B));
  let x=L/length(A);let z=L/length(B);
  let normal=cross(s[r].p.xyz-s[l].p.xyz,s[next].p.xyz-s[i].p.xyz);
  normals[j]=normal/max(1.e-12,length(normal));
  var rest=dot(normalize(cross(A+B,width)),B*z-A*x);
  let sec=stats[1600u+6u*unit+select(0u,1u,j<7u)];
  var k=sec.y*sec.x*sec.x*length(width)/(10.92*L*L*L)*max(.015,1.-s[i].th.z);
  if(j<7u&&select(u.p[16].w<.5,u.p[45].w<.5,unit==0u)){
   // The stamped pulp dome can invert. Keep the signed plastic bend
   // separately from the cone hinge (.xy) and preserve fibre length.
   let addr=572000u+432u*unit+48u*j+h;
   let old=stats[addr].z;
   let turn=dot(normals[j],(pos[j].xyz-pos[j+1u].xyz)*x+(pos[j+2u].xyz-pos[j+1u].xyz)*z);
   let delta=turn-rest-old;
   // In a formed cap the bend localizes inside one strip. On unloading,
   // fibre interlock resists opening the set crease.
   let limit=sec.z*L*L/sec.x*u.p[46].x*select(.6,4.,old*delta<0.);
   let bend=old+.16*sign(delta)*max(0.,abs(delta)-limit);
   stats[addr].z=bend;
   rest+=bend;
   let scar=smoothstep(.01,.32,abs(bend)/L);
   k*=1.-.38*scar;
   tmp[i].v.w=max(tmp[i].v.w,scar);
  }
  terms[j]=vec4f(x,z,rest,1./(k*dt*dt));
 }
 for(var passId=0u;passId<iterations(5u,2u);passId++){
  for(var m=0u;m<15u;m++){
   let j=select(m,14u-m,passId%2u==1u);
   let t=terms[j];
   if(t.x==0.){continue;}
   let a=pos[j];let b=pos[j+1u];let c=pos[j+2u];
   let diff=(a.xyz-b.xyz)*t.x+(c.xyz-b.xyz)*t.y;
   let mid=t.x+t.y;
   let delta=(dot(normals[j],diff)-t.z-t.w*multipliers[j])/(t.x*t.x*a.w+mid*mid*b.w+t.y*t.y*c.w+t.w);
   multipliers[j]+=delta;
   let p=normals[j]*delta;
   pos[j]-=vec4f(p*(a.w*t.x),0.);
   pos[j+1u]+=vec4f(p*(b.w*mid),0.);
   pos[j+2u]-=vec4f(p*(c.w*t.y),0.);
  }
 }
 for(var j=0u;j<17u;j++){
  let i=ids[j];
  tmp[i].v+=vec4f((pos[j].xyz-tmp[i].p.xyz)/dt,0.);
  tmp[i].p=vec4f(pos[j].xyz,tmp[i].p.w);
 }
}

// A through-bolt takes tensile load along its axis. The drilled seat
// reacts to transverse bearing where the shaft crosses the front skin.
// All three endpoints move. The captive nut remains with the rear skin.
fn boltSolve(n:u32){
 let spec=vec4u(stats[575000u+2u*n]);
 if(spec.w==0u||atomicLoad(&cuts[spec.w])!=0u){return;}
 let stock=stats[575001u+2u*n];
 let i=spec.x;let j=spec.y;let h=spec.z;
 let unit=u32(nodes[i].wall.w)/20u;
 let strength=select(1.,u.p[43].x,unit==u32(u.p[43].w));
 let w=nodes[i].r.w;let v=nodes[j].r.w;let z=nodes[h].r.w;
 let L=distance(nodes[i].r.xyz,nodes[j].r.xyz);
 let f=distance(nodes[i].r.xyz,nodes[h].r.xyz)/L;
 let x=tmp[i].p.xyz;let y=tmp[j].p.xyz;let r=tmp[h].p.xyz;
 let d=x-y;let len=max(length(d),1.e-9);let axis=d/len;
 let ea=200.e9*.503*stock.y*stock.y;
 let axial=(len-L)/(w+v+L/(ea*dt*dt));
 let offset=(x-r)-d*f;
 let perp=offset-axis*dot(axis,offset);
 let shear=perp/(w*(1.-f)*(1.-f)+v*f*f+z+L/(.23*ea*dt*dt));
 let load=length(vec2f(max(0.,axial),length(shear)*1.6))/(dt*dt);
 if(load>stock.x*strength*min(1.,strength*4.)||atomicLoad(&cuts[u32(stock.z)])!=0u){
  if(atomicExchange(&cuts[spec.w],1u)==0u){
   atomicAdd(&grid[30000],1u);atomicAdd(&grid[select(30004u,30005u,unit>0u)],1u);atomicAdd(&grid[30030u+unit],1u);
  }
  return;
 }
 let p=-w*(axial*axis+(1.-f)*shear);
 let q=v*(axial*axis-f*shear);
 let b=z*shear;
 tmp[i].p+=vec4f(p,0.);tmp[i].v+=vec4f(p/dt,0.);
 tmp[j].p+=vec4f(q,0.);tmp[j].v+=vec4f(q/dt,0.);
 tmp[h].p+=vec4f(b,0.);tmp[h].v+=vec4f(b/dt,0.);
}

// Four independent through-section ties in each sector of the stamping.
// No links bridge circumferential tears. In-plane plasticity stays in
// internalBonds while these short transverse links carry the bearing load.
fn flangeSolve(h:u32){
 let slot=575065u+3u*h;
 let ea=stats[slot+2u].x;
 if(ea<=0.){return;}
 let ids=vec4u(stats[slot]);let cuts4=vec4u(stats[slot+1u]);
 var p:array<vec3f,4>;var inv:vec4f;var lambda=vec4f(0.);
 var lengths=vec4f(0.);
 for(var k=0u;k<4u;k++){
  p[k]=tmp[ids[k]].p.xyz;inv[k]=nodes[ids[k]].r.w;
  let a=k%2u;let b=select(2u+a,3u-a,k>=2u);
  if(atomicLoad(&cuts[cuts4[k]])==0u){lengths[k]=distance(nodes[ids[a]].r.xyz,nodes[ids[b]].r.xyz);}
 }
 for(var passId=0u;passId<4u;passId++){
  for(var k=0u;k<4u;k++){
   if(lengths[k]==0.){continue;}
   let a=k%2u;let b=select(2u+a,3u-a,k>=2u);
   let dx=p[b]-p[a];let l=max(length(dx),1e-9);
   let compliance=1./(.25*ea*dt*dt);
   let change=(l-lengths[k]-lambda[k]*compliance)/(inv[a]+inv[b]+compliance);
   lambda[k]+=change;
   let correction=dx*(change/l);
   p[a]+=inv[a]*correction;p[b]-=inv[b]*correction;
  }
 }
 for(var k=0u;k<4u;k++){
  let i=ids[k];
  tmp[i].v+=vec4f((p[k]-tmp[i].p.xyz)/dt,0.);
  tmp[i].p=vec4f(p[k],tmp[i].p.w);
 }
}
