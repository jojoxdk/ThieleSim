// Once per display batch. The solver state is read-only.
@group(0) @binding(0) var<storage,read> points:array<vec4f>;
@group(0) @binding(1) var<storage,read> ids:array<u32>;
@group(0) @binding(2) var<storage,read_write> xyz:array<vec4f>;
@compute @workgroup_size(128)
fn gather(@builtin(global_invocation_id) gid:vec3u){
 if(gid.x<arrayLength(&ids)){xyz[gid.x]=points[4u*ids[gid.x]];}
}
