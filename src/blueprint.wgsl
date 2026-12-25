// Orthographic line drawings from the undeformed physical mesh. Each viewport
// is an independent technical plate. Share visibility rules with the scene.
struct View {center:vec4f, right:vec4f, up:vec4f, back:vec4f}
@group(0) @binding(0) var<storage,read> nodes:array<vec4f>;
@group(0) @binding(1) var<storage,read> faces:array<vec4u>;
@group(0) @binding(2) var<storage,read> views:array<View>;
struct Ink {
 @builtin(position) p:vec4f,
 @location(0) side:f32,
 @location(1) @interpolate(flat) tag:vec2u,
 @location(2) xyz:vec3f
}
@vertex fn plate(@builtin(vertex_index) i:u32,@builtin(instance_index) j:u32)->Ink{
 let v=views[j];let face=faces[i/3u];
 let sec=u32(v.center.w);let wire=face.w==13u||face.w==42u;let mat=select(face.w,13u,wire);
 var p=nodes[4u*face[i%3u]].xyz;
 if(wire){
  let start=nodes[4u*face.x].xyz;let end=nodes[4u*face.y].xyz;
  let u=i%3u+select(0u,3u,face.w==42u);
  let t=array<u32,6>(0u,1u,2u,0u,2u,3u)[u];
  let side=normalize(cross(v.back.xyz,end-start)+vec3f(1e-12,0.,0.));
  p=select(start,end,t==1u||t==2u)+side*select(-1.,1.,t>=2u)*max(.007/v.up.w,nodes[4u*face.x+3u].z);
 }
 let rel=p-v.center.xyz;
 let q=vec3f(dot(v.right.xyz,rel),dot(v.up.xyz,rel),dot(v.back.xyz,rel));
 let other=nodes[4u*face.x+2u].w>=20.;
 let skip=(mat>=15u&&mat<=17u)||(other&&((sec>=20u&&sec<=24u)||sec==31u||sec==32u));
 let pos=vec4f(q.x*v.right.w,q.y*v.up.w,.5-q.z*v.back.w,1.);
 return Ink(select(pos,vec4f(-2.,-2.,-2.,1.),skip),p.x,vec2u(mat,sec),q);
}
@fragment fn relief(v:Ink)->@location(0) vec4f{
 let n=normalize(cross(dpdx(v.xyz),dpdy(v.xyz)));
 if(invisible(v.tag.y,v.tag.x,v.side>0.)){discard;}
 return vec4f(n.xy*sign(n.z),v.p.z,f32(v.tag.x+1u));
}
@group(0) @binding(3) var surface:texture_2d<f32>;
@group(0) @binding(4) var paper:texture_storage_2d<rgba8unorm,write>;
fn norm(p:vec4f)->vec3f{return vec3f(p.xy,sqrt(max(0.,1.-dot(p.xy,p.xy))));}
@compute @workgroup_size(8,8) fn ink(@builtin(global_invocation_id) id:vec3u){
 let pos=vec2i(id.xy);if(any(pos>=vec2i(textureDimensions(surface)))){return;}
 let a=textureLoad(surface,pos,0);
 let mat=u32(a.w)-1u;
 let copper=mat==6u||mat==12u||mat==13u||mat==41u;
 let soft=mat==4u||mat==5u||mat==2u||mat==11u||mat==39u;
 let hue=select(select(vec3f(.70,.87,1.),vec3f(.31,1.,.85),soft),vec3f(1.,.68,.25),copper);
 let grid=any((pos%20)==vec2i(0));
 var col=select(vec3f(.040,.097,.164),vec3f(.08,.155,.225),grid);
 var line=0.;
 for(var k=0u;k<4u;k++){
  let d=array<vec2i,4>(vec2i(-1,0),vec2i(1,0),vec2i(0,1),vec2i(0,-1))[k];
  let b=textureLoad(surface,pos+d,0);
  if(a.w!=b.w||abs(a.z-b.z)>.018){line=1.;}
  else if(a.w>0.){line=max(line,smoothstep(.035,.38,1.-dot(norm(a),norm(b))));}
 }
 if(a.w>0.){
  let light=.15+.21*abs(dot(norm(a),vec3f(.44,.74,.5)));
  col=mix(col,hue,light+.05*select(0.,1.,(pos.x+pos.y)%6==0));
 }
 col=mix(col,hue,line*select(.78,.95,a.w>0.));
 textureStore(paper,pos,vec4f(col,1.));
}
