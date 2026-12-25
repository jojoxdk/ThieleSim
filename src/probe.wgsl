// Finite-mass sphere. Each contact is scattered to the actual triangle
// vertices and an equal, opposite impulse is returned to the sphere.
fn closestPatch(d:vec3f,ab:vec3f,ac:vec3f)->vec3f{
 let da=dot(d,ab);let db=dot(d,ac);
 let aa=dot(ab,ab);let bb=dot(ac,ac);let crossTerm=dot(ab,ac);
 let det=aa*bb-crossTerm*crossTerm;
 let uv=vec2f(da*bb-db*crossTerm,db*aa-da*crossTerm)/max(det,1.e-25);
 if(det>1.e-24&&min(uv.x,uv.y)>=0.&&uv.x+uv.y<=1.){return vec3f(1.-uv.x-uv.y,uv);}
 let bc=ac-ab;
 let u0=clamp(da/max(aa,1.e-18),0.,1.);
 let u1=clamp(db/max(bb,1.e-18),0.,1.);
 let u2=clamp(dot(d-ab,bc)/max(dot(bc,bc),1.e-18),0.,1.);
 let v0=d-u0*ab;let v1=d-u1*ac;let v2=d-ab-u2*bc;
 let best=select(vec3f(1.-u0,u0,0.),vec3f(1.-u1,0.,u1),dot(v0,v0)>dot(v1,v1));
 return select(best,vec3f(0.,1.-u2,u2),dot(v2,v2)<min(dot(v0,v0),dot(v1,v1)));
}
@compute @workgroup_size(128) fn probeContact(@builtin(global_invocation_id) gid:vec3u){
 let index=u32(u.p[46].y+u.p[47].x)+gid.x;
 if(index>=arrayLength(&links)){return;}
 let record=links[index];let cut=vec4u(record.b);
 if((atomicLoad(&cuts[cut.x])|atomicLoad(&cuts[cut.y])|atomicLoad(&cuts[cut.z]))!=0u){return;}
 if(record.a.w==13.&&atomicLoad(&cuts[cut.w])!=0u){return;}
 if(record.a.w==31.){
  let sides=bitcast<vec4u>(stats[380000u+cut.w]);
  let a=(atomicLoad(&cuts[sides.x])|atomicLoad(&cuts[sides.y]))!=0u;
  let b=(atomicLoad(&cuts[sides.z])|atomicLoad(&cuts[sides.w]))!=0u;
  if(a==b){return;}
 }
 let f=vec3u(record.a.xyz);let ball=stats[16].xyz;let speed=stats[17].xyz;
 if(stats[180].x>0.){
  propSurface(f,select(0.,nodes[f.x].range.z,record.a.w==13.),false,false);
  if(u.p[5].x<0.){return;}
 }
 let a=s[f.x];let b=s[f.y];let c=s[f.z];
 let r=u.p[4].w+select(0.,nodes[f.x].range.z,record.a.w==13.);
 if(any(ball+r<min(min(a.p.xyz,b.p.xyz),c.p.xyz))||any(ball-r>max(max(a.p.xyz,b.p.xyz),c.p.xyz))){return;}
 let ab=b.p.xyz-a.p.xyz;let ac=c.p.xyz-a.p.xyz;
 let w=closestPatch(ball-a.p.xyz,ab,ac);
 let delta=ball-a.p.xyz-w.y*ab-w.z*ac;
 let dist=length(delta);if(dist>=r||dist<1.e-10){return;}
 let normal=delta/dist;
 let dv=speed-(a.v.xyz*w.x+b.v.xyz*w.y+c.v.xyz*w.z);
 // Share the penalty over incident faces. A cap apex belongs to 48
 // triangles. Their sum must not kick that vertex 48 times per step.
 let degree=vec3f(nodes[f.x].range.y,nodes[f.y].range.y,nodes[f.z].range.y);
 let inverse=1./u.p[5].y+dot(w*max(vec3f(1.),degree*.62),vec3f(nodes[f.x].r.w,nodes[f.y].r.w,nodes[f.z].r.w));
 let vn=dot(normal,dv);let slip=dv-vn*normal;
 let load=max(0.,(r-dist)*3.8e8-10400.*vn)/inverse;
 let force=load*normal-slip*min(u.p[5].w*load/max(length(slip),1e-8),4000./inverse);
 for(var axis=0u;axis<3u;axis++){
  var sum=0;
  for(var h=0u;h<3u;h++){
   let piece=i32(round(force[axis]*w[h]*1.e4));
   atomicSub(&cuts[200000u+3u*f[h]+axis],bitcast<u32>(piece));sum+=piece;
  }
  atomicAdd(&grid[30040u+axis],bitcast<u32>(sum));
 }
}
fn advanceProbe(){
 var velocity=stats[17].xyz;let position=stats[16].xyz;
 var reaction=vec3f(0.);
 for(var axis=0u;axis<3u;axis++){
  reaction[axis]=f32(bitcast<i32>(atomicExchange(&grid[30040u+axis],0u)))*.0001;
 }
 var force=reaction;
 if(u.p[5].x==0.){force+=handleForce(u.p[4].xyz-position,velocity,1./u.p[5].y,u.p[5].z,1.);}
 velocity+=dt*(force/u.p[5].y+u.p[3].xyz);
 let floorY=u.p[4].w-stats[1325].y;
 if(position.y+dt*velocity.y<floorY){
  let jump=max(0.,(floorY-position.y)/dt-velocity.y);
  velocity.y+=jump;
  velocity-=vec3f(velocity.x,0.,velocity.z)*min(1.,jump*.47/max(.0001,length(velocity.xz)));
 }
 stats[16]=vec4f(position+dt*velocity,u.p[6].w);
 stats[17]=vec4f(velocity,length(reaction));
 stats[19].x=max(stats[19].x,length(reaction));
}

// Dynamic broad phase for the outer and inner skins, hole returns and braces.
var<workgroup> lowBox:array<vec3f,256>;
var<workgroup> highBox:array<vec3f,256>;
@compute @workgroup_size(256)
fn panelBounds(@builtin(global_invocation_id) gid:vec3u,@builtin(local_invocation_index) t:u32){
 refitPanel(gid,t,false);
}
@compute @workgroup_size(256)
fn sweptBounds(@builtin(global_invocation_id) gid:vec3u,@builtin(local_invocation_index) t:u32){
 refitPanel(gid,t,true);
}
fn refitPanel(gid:vec3u,t:u32,swept:bool){
 let k=gid.x;
 lowBox[t]=vec3f(1e20);highBox[t]=vec3f(-1e20);
 if(k<u32(stats[575064].x)){
  let f=bitcast<vec4u>(stats[576000u+2u*k]);
  let a=s[f.x].p.xyz;let b=s[f.y].p.xyz;let c=s[f.z].p.xyz;
  lowBox[t]=min(a,min(b,c));highBox[t]=max(a,max(b,c));
  if(swept){
   let p=tmp[f.x].p.xyz;let q=tmp[f.y].p.xyz;let r=tmp[f.z].p.xyz;
   lowBox[t]=min(lowBox[t],min(p,min(q,r)));highBox[t]=max(highBox[t],max(p,max(q,r)));
  }
 }
 for(var stride=16u;stride>0u;stride>>=1u){
  workgroupBarrier();
  if(t%32u<stride){lowBox[t]=min(lowBox[t],lowBox[t+stride]);highBox[t]=max(highBox[t],highBox[t+stride]);}
 }
 workgroupBarrier();
 if(t%32u==0u){
  let slot=633000u+2u*(k/32u);
  stats[slot]=vec4f(lowBox[t],0.);stats[slot+1u]=vec4f(highBox[t],0.);
 }
 // The triangles are spatially sorted. A parent encloses eight adjacent
 // tiles, refitted from this tick including separated fragments.
 if(t==0u){
  var lo=lowBox[0];var hi=highBox[0];
  for(var j=32u;j<256u;j+=32u){lo=min(lo,lowBox[j]);hi=max(hi,highBox[j]);}
  let parent=634300u+2u*(k/256u);
  stats[parent]=vec4f(lo,0.);stats[parent+1u]=vec4f(hi,0.);
 }
}
var<workgroup> maxLoad:array<f32,32>;
@compute @workgroup_size(32)
fn metalPanel(@builtin(workgroup_id) gid:vec3u,@builtin(local_invocation_index) lane:u32){
 let count=vec3u(stats[575064].xyz);

 let data=stats[616000u+gid.x];let i=u32(data.x);
 let x=s[i].p.xyz;let speed=s[i].v.xyz;
 let h=dt*contactStride();
 let reach=data.y+h*length(speed);
 var best=0.;var face=vec3u(0);var bary=vec3f(0.);var response=vec3f(0.);
 for(var base=0u;base<count.y;base+=8u){
  let parent=634300u+base/4u;
  if(any(x+reach<stats[parent].xyz)||any(x-reach>stats[parent+1u].xyz)){continue;}
  for(var tile=base;tile<min(count.y,base+8u);tile++){
  let slot=633000u+tile*2u;
  if(any(x+reach<stats[slot].xyz)||any(x-reach>stats[slot+1u].xyz)){continue;}
  let k=tile*32u+lane; if(k<count.x){
   let f=bitcast<vec4u>(stats[576000u+2u*k]).xyz;
   let a=s[f.x].p.xyz;let b=s[f.y].p.xyz;let c=s[f.z].p.xyz;
   if(any(x+reach<min(a,min(b,c)))||any(x-reach>max(a,max(b,c)))){continue;}
   let cut=bitcast<vec4u>(stats[576001u+2u*k]);
   if((atomicLoad(&cuts[cut.x])|atomicLoad(&cuts[cut.y])|atomicLoad(&cuts[cut.z]))!=0u){continue;}
   let w=closestPatch(x-a,b-a,c-a);
   let delta=x-(a*w.x+b*w.y+c*w.z);let dist=length(delta);
   if(dist>reach||dist<1.e-10){continue;}
   let normal=delta/dist;
   let rel=speed-(s[f.x].v.xyz*w.x+s[f.y].v.xyz*w.y+s[f.z].v.xyz*w.z);
   let vn=dot(normal,rel);
   // A washer seated flush or a fitted edge must start stress-free.
   // Measure the initial clearance at this material point on the panel.
   let rest=nodes[f.x].r.xyz*w.x+nodes[f.y].r.xyz*w.y+nodes[f.z].r.xyz*w.z;
   let radius=min(data.y,distance(nodes[i].r.xyz,rest));
   let depth=radius-dist;
   if(depth<=min(0.,h*vn)){continue;}
   let inv=nodes[i].r.w+dot(w*w,vec3f(nodes[f.x].r.w,nodes[f.y].r.w,nodes[f.z].r.w));
   let slip=rel-normal*vn;
   let acc=max(0.,min(depth*(3.6e8/contactStride())-vn*19500.,(depth/h-vn)/dt));
   let score=acc/inv;
   if(score>best){
    best=score;face=f;bary=w;
    response=normal*score-slip*min(.34*score/max(1e-7,length(slip)),7000./inv);
   }
  }
 }
 }
 maxLoad[lane]=best;
 workgroupBarrier();
 // Keep one contact at shared edges, including a deterministic tie break.
 var chosen=true;
 for(var r=0u;r<32u;r++){
  if(maxLoad[r]>best||(maxLoad[r]==best&&r<lane)){chosen=false;}
 }
 if(!chosen||best<=0.){return;}
 atomicAdd(&grid[30001],1u);
 for(var d=0u;d<3u;d++){
  var sum=0;
  for(var h=0u;h<3u;h++){
   let piece=i32(round(response[d]*bary[h]*1.e4));
   atomicSub(&cuts[200000u+3u*face[h]+d],bitcast<u32>(piece));sum+=piece;
  }
  atomicAdd(&cuts[200000u+3u*i+d],bitcast<u32>(sum));
 }
}

// Sweep the steel skin from the current state to the actual substep result.
// A constraint is unilateral. An opening gap never pulls a loose driver back.
fn rimWeight(i:u32,w:f32){
 if(w>0.){atomicAdd(&grid[2070000u+i],u32(ceil(65536.*w)));}
}
@compute @workgroup_size(32)
fn rimSweep(@builtin(workgroup_id) gid:vec3u,@builtin(local_invocation_index) lane:u32){
 let record=bitcast<vec4u>(stats[635000u+gid.x]);
 let i=record.x;let j=record.y;let point=i==j;
 let row=640000u+4u*gid.x;
 let cache=637500u+gid.x;
 let prior=stats[cache];
 if(lane==0u){stats[row]=vec4f(0.);}
 storageBarrier();
 if(!point&&atomicLoad(&cuts[record.w])!=0u){return;}
 let start=s[i].p.xyz;let end=tmp[i].p.xyz;
 let other=s[j].p.xyz;let next=tmp[j].p.xyz;
 let tol=2.e-6;
 // Keep a residual contact in the search even if a shared vertex
 // prevented full separation on the preceding Jacobi pass.
 let margin=select(tol,min(.001,.2*stats[1328].y),point&&prior.w>0.);
 let lo=min(min(start,end),min(other,next))-margin;
 let hi=max(max(start,end),max(other,next))+margin;
 let count=vec3u(stats[575064].xyz);

 var best=0.;var face=vec3u(0);var weights=vec3f(0.);
 var direction=vec3f(0.);var fraction=0.;var key=0u;
 for(var base=0u;base<count.y;base+=8u){
  let parent=634300u+base/4u;
  if(any(hi<stats[parent].xyz)||any(lo>stats[parent+1u].xyz)){continue;}
  for(var tile=base;tile<min(count.y,base+8u);tile++){
   let slot=633000u+tile*2u;
   if(any(hi<stats[slot].xyz)||any(lo>stats[slot+1u].xyz)){continue;}
   let k=tile*32u+lane;
   if(k>=count.x){continue;}
   let f=bitcast<vec4u>(stats[576000u+2u*k]).xyz;
   let a=s[f.x].p.xyz;let b=s[f.y].p.xyz;let c=s[f.z].p.xyz;
   let p=tmp[f.x].p.xyz;let q=tmp[f.y].p.xyz;let r=tmp[f.z].p.xyz;
   if(any(hi<min(min(a,p),min(min(b,q),min(c,r))))||
      any(lo>max(max(a,p),max(max(b,q),max(c,r))))){continue;}
   let cut=bitcast<vec4u>(stats[576001u+2u*k]);
   if((atomicLoad(&cuts[cut.x])|atomicLoad(&cuts[cut.y])|atomicLoad(&cuts[cut.z]))!=0u){continue;}
   if(point){
    let raw=cross(b-a,c-a);let after=cross(q-p,r-p);
    if(min(length(raw),length(after))<1.e-12){continue;}
    var n=normalize(raw);var normal=normalize(after);
    // Preserve the contact side through small residual penetration.
    var side=dot(start-a,n);
    let retained=prior.w==f32(k+1u)||(prior.w>0.&&abs(side)<margin&&abs(dot(prior.xyz,n))>.85);
    if(retained){side=dot(prior.xyz,n);}
    else if(abs(side)<tol){side=dot(s[record.z].p.xyz-start,n);}
    if(side<0.){n=-n;normal=-normal;}
    let gap=dot(start-a,n);let depth=-dot(end-p,normal);
    if(depth<=best||gap< -margin){continue;}
    let t=select(clamp(gap/max(gap+depth,1.e-10),0.,1.),1.,gap<=0.);
    let origin=mix(a,p,t);
    let ab=mix(b,q,t)-origin;let ac=mix(c,r,t)-origin;
    let delta=mix(start,end,t)-origin;
    let w=closestPatch(delta,ab,ac);
    let offset=delta-ab*w.y-ac*w.z;
    if(length(cross(offset,mix(n,normal,t)))>tol){continue;}
    best=depth;face=f;weights=w;direction=normal;fraction=0.;key=k+1u;
   }else{
    // Two finite edges can cross between vertices. Solve the signed
    // separation, then check both segment parameters at the impact time.
    let old=array<vec3f,3>(a,b,c);let proposed=array<vec3f,3>(p,q,r);
    for(var u=0u;u<3u;u++){
     let v=(u+1u)%3u;
     let e=old[v]-old[u];let g=proposed[v]-proposed[u];
     let before=cross(other-start,e);let after=cross(next-end,g);
     let d0=dot(start-old[u],before);let d1=dot(end-proposed[u],after);
     if(d0*d1>=0.||abs(d0)<tol*length(before)||abs(d1)<=best*length(after)){continue;}
     let t=d0/(d0-d1);
     let l=mix(other-start,next-end,t);let m=mix(e,g,t);
     let sep=mix(old[u]-start,proposed[u]-end,t);
     let plane=cross(l,m);let sq=dot(plane,plane);
     if(sq<1.e-22){continue;}
     let along=dot(cross(sep,m),plane)/sq;
     let across=dot(cross(sep,l),plane)/sq;
     if(min(along,across)<=.001||max(along,across)>=.999){continue;}
     // A nearly parallel edge can rotate its normal through a large
     // angle. Only oppose the actual closing motion at the crossing.
     let normal=normalize(after)*sign(d0);
     let relative=mix(end-start,next-other,along)-mix(proposed[u]-old[u],proposed[v]-old[v],across);
     let depth=min(abs(d1)/length(after),-dot(relative,normal));
     if(depth<=best){continue;}
     best=depth;face=f;weights=vec3f(0.);weights[u]=1.-across;weights[v]=across;
     direction=normal;fraction=along;key=k+1u;
    }
   }
  }
 }
 maxLoad[lane]=best;
 workgroupBarrier();
 var chosen=true;
 for(var k=0u;k<32u;k++){
  if(maxLoad[k]>best||(maxLoad[k]==best&&k<lane)){chosen=false;}
 }
 if(!chosen){return;}
 stats[cache]=vec4f(direction,f32(key));
 if(best<=0.){return;}
 stats[row]=vec4f(direction,best/dt);
 stats[row+1u]=vec4f(vec3f(face),fraction);
 stats[row+2u]=vec4f(weights,0.);
 stats[row+3u]=vec4f(0.);
 rimWeight(i,1.-fraction);rimWeight(j,fraction);
 for(var k=0u;k<3u;k++){rimWeight(face[k],weights[k]);}
 atomicAdd(&grid[30001],1u);
}

// Shared panel nodes must not receive several independent full corrections.
// Use a weighted Jacobi diagonal and project each accumulated impulse onto
// the friction cone. Integer sums give both bodies the same reaction.
fn rimDelta(i:u32,src:u32)->vec4f{
 var dv=vec3f(0.);
 if(src!=0u){
  for(var d=0u;d<3u;d++){
   dv[d]=f32(bitcast<i32>(atomicLoad(&grid[src+3u*i+d])))*1.e-7;
  }
 }
 return vec4f(dv,f32(atomicLoad(&grid[2070000u+i]))/65536.)*nodes[i].r.w;
}
fn rimPush(i:u32,d:u32,value:i32,dst:u32){
 if(value==0){return;}
 if(dst==0u){atomicAdd(&cuts[200000u+3u*i+d],bitcast<u32>(value));}
 else{atomicAdd(&grid[dst+3u*i+d],bitcast<u32>(value));}
}
fn resolveRim(k:u32,src:u32,dst:u32){
 let row=640000u+4u*k;
 let hit=stats[row];
 if(hit.w<=0.){return;}
 let pair=bitcast<vec2u>(stats[635000u+k].xy);
 let i=pair.x;let j=pair.y;
 let face=vec3u(stats[row+1u].xyz);let fraction=stats[row+1u].w;
 let weights=stats[row+2u].xyz;
 let metal=mix(rimDelta(i,src),rimDelta(j,src),fraction);
 let panel=rimDelta(face.x,src)*weights.x+rimDelta(face.y,src)*weights.y+rimDelta(face.z,src)*weights.z;
 let inv=metal.w+panel.w;
 let relative=mix(tmp[i].v.xyz,tmp[j].v.xyz,fraction)-
   (tmp[face.x].v.xyz*weights.x+tmp[face.y].v.xyz*weights.y+tmp[face.z].v.xyz*weights.z);
 let slip=relative-hit.xyz*dot(relative,hit.xyz);
 let trial=stats[row+3u].xyz+(hit.xyz*hit.w-slip-metal.xyz+panel.xyz)/inv;
 let normal=max(0.,dot(trial,hit.xyz));
 let shear=trial-hit.xyz*normal;
 let impulse=hit.xyz*normal+shear*min(1.,.34*normal/max(length(shear),1.e-12));
 stats[row+3u]=vec4f(impulse,0.);
 for(var d=0u;d<3u;d++){
  var sum=0;
  for(var h=0u;h<3u;h++){
   let piece=i32(round(impulse[d]*weights[h]*1.e7));
   rimPush(face[h],d,-piece,dst);sum+=piece;
  }
  let share=i32(round(f32(sum)*fraction));
  rimPush(i,d,sum-share,dst);rimPush(j,d,share,dst);
 }
}
@compute @workgroup_size(128) fn rimFirst(@builtin(global_invocation_id) id:vec3u){resolveRim(id.x,0u,2086384u);}
@compute @workgroup_size(128) fn rimSecond(@builtin(global_invocation_id) id:vec3u){resolveRim(id.x,2086384u,2135536u);}
@compute @workgroup_size(128) fn rimLast(@builtin(global_invocation_id) id:vec3u){resolveRim(id.x,2135536u,0u);}
