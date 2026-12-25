
// One continuous braid / helix / braid. Alternating disjoint edge sets
// transfer tension through neighboring spans. The implicit correction uses
// EA/L and reduced mass. A failed edge is never added back to the solver.
// Each lane processes both parities for each group of 2*PAIR_WIDTH
// consecutive spans. The last pair need not be complete.
const LAMBDA_COUNT=2u*((624u+PAIR_WIDTH-1u)/PAIR_WIDTH);
var<workgroup> sx:array<f32,1248>;
var<workgroup> sy:array<f32,1248>;
var<workgroup> sz:array<f32,1248>;
fn wirePos(k:u32)->vec3f{return vec3f(sx[k],sy[k],sz[k]);}
fn setWirePos(k:u32,p:vec3f){sx[k]=p.x;sy[k]=p.y;sz[k]=p.z;}
@compute @workgroup_size(PAIR_WIDTH) fn strand(@builtin(workgroup_id) group:vec3u,@builtin(local_invocation_index) lane:u32){
 let unit=group.x;let shift=u32(stats[1650][unit]);
 let base=828000u+(max(1u,unit)-1u)*4000u;
 let edges=select(3650u,base,unit>0u);
 let turns=select(5000u,base+1260u,unit>0u);
 let history=select(11500u,base+2400u,unit>0u);
 let count=u32(u.p[45].x)+96u;
 var seat=vec3f(0.);var seatLambda=0.;
 let lug=stats[select(1623u,base+1250u,unit>0u)+min(lane,1u)];
 let post=u32(lug.y);
 if(lane<2u){seat=s[post].p.xyz;}
 var lambda:array<f32,LAMBDA_COUNT>;
 var seamLambda:array<f32,LAMBDA_COUNT>;
 for(var k=lane;k<count;k+=PAIR_WIDTH){setWirePos(k,s[(shift+conductorNode(k))].p.xyz);}
 workgroupBarrier();
 for(var iter=0u;iter<2u*iterations(6u,2u);iter++){
  // On the odd half-step the free endpoints are not in use by the
  // helix pass. Resolve their extension against the movable crimp.
  if(lane<2u&&iter%2u==1u&&atomicLoad(&cuts[u32(lug.z)])==0u){
   let k=select(0u,count-1u,lane==1u);
   let x=wirePos(k);let d=seat-x;let l=max(1.e-10,length(d));
   let wa=nodes[u32(lug.x)].r.w;let wb=nodes[post].r.w;
   let alpha=lug.w/(dt*dt*3.5e9*stats[1620].y);
   let dl=max(-seatLambda,(l-lug.w-alpha*seatLambda)/(wa+wb+alpha));
   seatLambda+=dl;
   seat-=wb*dl*d/l;setWirePos(k,x+wa*dl*d/l);
  }
  // Alternating rows of the helix. A pair exchanges equal and opposite
  // impulses. Varnish bonds have their own cuts, separate from electrical
  // continuity and adhesion to the paper. No target radius or centre.
  for(var pair=lane;pair<576u;pair+=PAIR_WIDTH){
   let turn=2u*(pair/48u)+iter%2u;
   if(turn>=23u){continue;}
   let offset=turn*48u+pair%48u;
   let link=stats[turns+offset];
   if(atomicLoad(&cuts[u32(link.x)])!=0u){continue;}
   let a=shift+u32(u.p[49].x)+offset;let b=a+48u;
   let i=48u+offset;let j=i+48u;
   let p=wirePos(i);let q=wirePos(j);
   let diff=q-p;let len=max(length(diff),1.e-10);
   let heat=max(s[a].th.x,s[b].th.x);
   let resin=select(clamp((330.-heat)/120.,.15,1.),1.,immune(2u));
   let stiffness=2.1e7*link.z*resin;
   let compliance=1./(dt*dt*stiffness);
   let wa=nodes[a].r.w;let wb=nodes[b].r.w;
   let k=2u*(pair/PAIR_WIDTH)+iter%2u;
   let delta=(len-link.y-compliance*seamLambda[k])/(wa+wb+compliance);
   seamLambda[k]+=delta;
   let corr=diff*(delta/len);
   setWirePos(i,p+wa*corr);setWirePos(j,q-wb*corr);
  }
  workgroupBarrier();
  for(var k=2u*lane+iter%2u;k+1u<count;k+=(2u*PAIR_WIDTH)){
   // The runouts are continuous conductors and also carry tension.
   let edge=stats[edges+k];
   if(atomicLoad(&cuts[u32(edge.z)])!=0u){continue;}
   let a=u32(edge.x);let b=u32(edge.y);let p=wirePos(k);let q=wirePos(k+1u);
   let span=q-p;let len=max(1.e-10,length(span));
   let braid=k<48u||k>=count-49u;
   let temp=max(s[a].th.x,s[b].th.x);
   let area=select(stats[1620].x,stats[1620].y,braid);
   let modulus=select(110.e9,3.5e9,braid)*clamp((1085.-temp)/750.,.02,1.);
   let alpha=edge.w/(dt*dt*modulus*area);
   let wa=nodes[a].r.w;let wb=nodes[b].r.w;
   let ix=(k/(2u*PAIR_WIDTH))*2u+k%2u;
   let inc=(len-edge.w*(1.+stats[history+k].x)-alpha*lambda[ix])/(wa+wb+alpha);
   // Bonded winding stock carries compression. A free strand
   // can buckle, and the braid is always tension only.
   let glued=!braid&&atomicLoad(&cuts[u32(links[u32(nodes[a].range.x)].a.y)])==0u&&atomicLoad(&cuts[u32(links[u32(nodes[b].range.x)].a.y)])==0u;
   let dl=select(max(-lambda[ix],inc),inc,glued);
   lambda[ix]+=dl;
   let corr=dl*span/len;
   setWirePos(k,p+wa*corr);setWirePos(k+1u,q-wb*corr);
  }
  workgroupBarrier();
 }
 if(lane<2u){
  let change=seat-s[post].p.xyz;
  s[post].p=vec4f(seat,s[post].p.w);s[post].v+=vec4f(change/dt,0.);
 }
 // Residual axial draw after load sharing. Each span owns one
 // irreversible rest-length increment. Elastic recoil never adds damage.
 for(var k=lane;k+1u<count;k+=PAIR_WIDTH){
  let edge=stats[edges+k];
  if(atomicLoad(&cuts[u32(edge.z)])!=0u){continue;}
  let braid=k<48u||k>=count-49u;
  let temp=max(s[u32(edge.x)].th.x,s[u32(edge.y)].th.x);
  let anneal=clamp((temp-160.)/925.,0.,1.);
  let lengthRatio=distance(wirePos(k),wirePos(k+1u))/edge.w;
  let old=stats[history+k].x;
  let takeup=select(.032,.15,braid)*(1.-.60*anneal);
  let excess=max(0.,lengthRatio-1.-takeup-old*1.12);
  if(excess>0.&&!immune(select(1u,32u,braid))){
   stats[history+k].x=old+.09*excess;
  }
 }
 for(var k=lane;k<count;k+=PAIR_WIDTH){
  let i=(shift+conductorNode(k));let p=wirePos(k);
  let dx=p-s[i].p.xyz;
  s[i].p=vec4f(p,s[i].p.w);s[i].v+=vec4f(dx/dt,0.);
 }
}
