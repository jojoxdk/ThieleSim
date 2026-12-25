// Cache transmittance and flame irradiance once per active voxel.
struct Cell {v:vec4f,gas:vec4f}
@group(0) @binding(0) var<storage,read> field:array<Cell>;
@group(0) @binding(1) var gasMap:texture_storage_3d<rgba16float,write>;
@group(0) @binding(2) var windMap:texture_storage_3d<rgba16float,write>;
@group(0) @binding(3) var<storage,read_write> bounds:array<atomic<u32>>;
fn cell(p:vec3i)->Cell{
 if(any(p<vec3i(0))||any(p>=vec3i(56,72,48))){return Cell();}
 return field[p.x+56*(p.y+72*p.z)];
}
@compute @workgroup_size(4,4,4)
fn pack(@builtin(global_invocation_id) g:vec3u){
 let p=vec3i(g);let a=cell(p);var tau=0.;var glow=0.;
 if(a.gas.x>.008||a.gas.z>.0002){
  for(var j=0u;j<3u;j++){
   atomicMax(&bounds[j],128u-g[j]);atomicMax(&bounds[4u+j],g[j]+1u);
  }
  for(var i=1;i<=9;i++){
   let k=(i+1)/2;
   tau+=cell(p+vec3i(-k,i,k)).gas.x;
   glow+=cell(p-vec3i(0,i,0)).gas.z/f32(i);
  }
 }
 textureStore(gasMap,p,vec4f(a.gas.xyz,glow));
 textureStore(windMap,p,vec4f(a.v.xyz,tau));
}
