from render import *
from views import aperture
def unit(a):return a/np.linalg.norm(a)

def camera(pivot,yaw,pitch,d,w,h,sample,section=0,mode=0):
 z=unit(np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),math.cos(yaw)*math.cos(pitch)]))
 x=unit(np.cross([0,1,0],z));y=np.cross(z,x)
 return np.array([[*(pivot+d*z),w],[*x,h],[*y,sample],[*-z,aperture(section)],[0,8 if 34<=section<=36 else section,mode,params[4,3]],[0]*4],'f')

def pixel_ray(m,x,y,w,h):
 # Same vertical aperture convention as the raster, glass and motion passes.
 offset=((x-w*.5)*m[1,:3]-(y-h*.5)*m[2,:3])/h
 if m[3,3]<0:return m[0,:3]-m[3,3]*offset,m[3,:3]
 return m[0,:3],unit(m[3,:3]+m[3,3]*offset)

def optical(pivot,yaw,pitch,d,w,h,section,mode,pose,ortho,reach):
 m=camera(pivot,yaw,pitch,d,w,h,0,section,mode)
 if ortho:
  # Zoom sets field height independently of the plane of ray origins.
  m[3,3]*=-d
  m[0,:3]=pivot-max(d,2.5*reach)*m[3,:3]
 return pose.apply(m)
