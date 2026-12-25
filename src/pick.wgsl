// Find the visible node IDs under a brush without downloading the image.
struct Brush { screen: vec4f, circle: vec4f, rect: vec4u }
@group(0) @binding(0) var<uniform> brush:Brush;
@group(0) @binding(1) var<storage,read> pixels:array<vec4f>;
@group(0) @binding(2) var<storage,read_write> hits:array<atomic<u32>>;
@compute @workgroup_size(8,8)
fn mark(@builtin(global_invocation_id) gid:vec3u){
 let pixel=brush.rect.xy+gid.xy;
 if(any(pixel>=brush.rect.zw)){return;}
 let delta=(vec2f(pixel)+.5)*brush.screen.zw/brush.screen.xy-brush.circle.xy;
 if(dot(delta,delta)>brush.circle.z*brush.circle.z){return;}
 let id=u32(pixels[2u*(pixel.x+pixel.y*u32(brush.screen.x))].w);
 let node=id>>7u;
 if((id&127u)<80u && node<arrayLength(&hits)){atomicStore(&hits[node],1u);}
}
