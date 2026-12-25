
// Woven cloth shear. For a material quadrilateral, C = u dot t,
// u = mean meridian, t = normalized mean hoop. This is a scalar
// invariant under rigid motion. The four gradients sum to zero and
// supply the matching torque, including on the two adhesive landings.
var<workgroup> clothStep:array<vec3f,912>;
fn webPoint(web:u32,index:u32)->u32{
 let row=index/48u+1u;
 return u32(stats[4920u+5u*web+row/4u][row%4u])+index%48u;
}
@compute @workgroup_size(216) fn weave(@builtin(workgroup_id) gid:vec3u,@builtin(local_invocation_index) lane:u32){
 shearSolve(gid.x,lane);
}
// Two skins share a lip and seat. Serialize their updates.
@compute @workgroup_size(216) fn weaveReturn(@builtin(workgroup_id) gid:vec3u,@builtin(local_invocation_index) lane:u32){
 shearSolve(u32(u.p[37].w)-1u+driveCount()+gid.x,lane);
}
fn shearSolve(web:u32,lane:u32){
 let spans=u32(stats[4920u+5u*web].x);
 let total=(spans+1u)*48u;
 for(var k=lane;k<total;k+=216u){
  let i=webPoint(web,k);clothStep[k]=tmp[i].v.xyz*dt;
 }
 workgroupBarrier();
 var lambda:array<f32,4>;
 // Physical positions, cut flags and compliance are fixed for these
 // iterations. Only the trial displacements and multipliers change.
 var patchInfo:array<vec4f,4>;var mass:array<vec4f,4>;
 var ab0:array<vec3f,4>;var cd0:array<vec3f,4>;var ac0:array<vec3f,4>;
 for(var color=0u;color<4u;color++){
   let row=2u*(lane/24u)+color/2u;
   let h=2u*(lane%24u)+color%2u;
   if(row<spans){
    let l=row*48u+h;let r=row*48u+(h+1u)%48u;
    let base=510000u+2592u*web+3u*l;
    let ids=vec4u(stats[base]);let links2=vec4u(stats[base+1u]);
    let law=stats[base+2u];
    var cut=atomicLoad(&cuts[ids.z])|atomicLoad(&cuts[ids.w]);
    for(var j=0u;j<4u;j++){cut|=atomicLoad(&cuts[links2[j]]);}
    if(cut==0u&&law.x>0.&&u.p[37].x>0.){
     let a=ids.x;let b=a-h+(h+1u)%48u;
     let c=ids.y;let d=c-h+(h+1u)%48u;
     let wa=nodes[a].r.w;let wb=nodes[b].r.w;let wc=nodes[c].r.w;let wd=nodes[d].r.w;
     let charred=max(max(s[a].th.z,s[b].th.z),max(s[c].th.z,s[d].th.z));
     let alpha=1./(dt*dt*law.x*select(u.p[37].x,1.,web+1u>=u32(u.p[37].w))*max(.005,1.-charred));
     patchInfo[color]=vec4f(alpha,law.y,f32(l),f32(r));
     mass[color]=vec4f(wa,wb,wc,wd);
     ab0[color]=s[b].p.xyz-s[a].p.xyz;
     cd0[color]=s[d].p.xyz-s[c].p.xyz;
     ac0[color]=s[c].p.xyz-s[a].p.xyz;
    }
   }
 }
 // Four disjoint colors include the wraparound at sector 47.
 for(var iter=0u;iter<3u;iter++){
  for(var phase=0u;phase<4u;phase++){
   let color=phase^(3u*(iter%2u));
   let info=patchInfo[color];
   if(info.x>0.){
     let alpha=info.x;let l=u32(info.z);let r=u32(info.w);
     let wa=mass[color].x;let wb=mass[color].y;let wc=mass[color].z;let wd=mass[color].w;
     let ab=ab0[color]+(clothStep[r]-clothStep[l]);
     let cd=cd0[color]+(clothStep[r+48u]-clothStep[l+48u]);
     let ac=ac0[color]+(clothStep[l+48u]-clothStep[l]);
     let hoop=.5*(ab+cd);let arm=ac+.5*(cd-ab);
     let width=max(1.e-8,length(hoop));let t=hoop/width;
     let shear=dot(arm,t);let g=(arm-t*shear)/width;
     let ga= -.5*(t+g);let gb=.5*(g-t);
     let w=(wa+wd)*dot(ga,ga)+(wb+wc)*dot(gb,gb);
     let dl=(info.y-shear-alpha*lambda[color])/(alpha+w);
     lambda[color]+=dl;
     clothStep[l]+=ga*(wa*dl);clothStep[r]+=gb*(wb*dl);
     clothStep[l+48u]-=gb*(wc*dl);clothStep[r+48u]-=ga*(wd*dl);
   }
   workgroupBarrier();
  }
 }
 for(var k=lane;k<total;k+=216u){
  let i=webPoint(web,k);
  let change=clothStep[k]-tmp[i].v.xyz*dt;
  tmp[i].v+=vec4f(change/dt,0.);tmp[i].p+=vec4f(change,0.);
 }
}
