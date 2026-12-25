"""Run the editable draft with the workbench solver. Preserve the paused model."""
from camera import camera
import engine as e, render as r, workmodel
import numpy as np,activity
class Preview:
 def __init__(self,source=None):
  self.source=source
  self.impact=r.studio.impact
  self.job=None;self.request=None;self.apply_when_ready=None
  self.backup=[]
  enc=e.dev.create_command_encoder()
  for src in (e.state,e.stats,e.grid,e.cuts,r.mapping,r.normal,r.faces,r.adjacent,r.studio.order,r.fumes.air):
   dest=e.dev.create_buffer(size=src.size,usage=e.U.COPY_DST|e.U.COPY_SRC)
   enc.copy_buffer_to_buffer(src,0,dest,0,src.size)
   self.backup.append((src,dest))
  e.q.submit([enc.finish()])
  self.original=e.N.copy(),r.studio.count,r.fumes.time,r.fumes.active,r.fumes.port,r.fumes.tick,r.fumes.faceCount
  self.model=None;self.previous=None;self.reading=e.stat.copy()
 def close(self):
  if self.job:activity.discard(self.job)
  enc=e.dev.create_command_encoder()
  for dest,src in self.backup:enc.copy_buffer_to_buffer(src,0,dest,0,src.size)
  e.q.submit([enc.finish()])
  e.N[:],r.studio.count,r.fumes.time,r.fumes.active,r.fumes.port,r.fumes.tick,r.fumes.faceCount=self.original
  if r.fumes.active:
   enc=e.dev.create_command_encoder();r.fumes.pack(enc);e.q.submit([enc.finish()])
  r.studio.impact=self.impact
  r.studio.last=None;r.studio.shadowKey=None
 def draw(self,enc,pw,ph,fmt,lab,slot):
  saved=e.params.copy()
  try:
   if self.request!=lab.b:
    if self.job:activity.discard(self.job)
    self.request=lab.b;self.job=None;lab.buildError=''
   if self.apply_when_ready!=lab.b:self.apply_when_ready=None
   if self.previous!=lab.b and not lab.dragging:
    reuse=self.source is not None and self.source.b==lab.b
    if not reuse and self.job is None:
     self.job=lab.print_jobs.submit(workmodel.Model,lab.b,defer_gpu=True)
     activity.start(self.job,'Build / '+(lab.b.alias or lab.b.print_file or lab.b.name),'BUILDING','Preparing enclosure and driver')
    if self.job is None or self.job.done():
     self.previous=lab.b
     try:
      if self.job:
       candidate=self.job.result()
       candidate.upload()
      else:candidate=self.source.preview_copy()
      candidate.attach(lab.hz,lab.volts)
      self.model=candidate
      self.config=e.params.copy();self.config[9,:2]=0;self.config[11,0]=0
      self.config[17,0]=0;self.config[14,2]=0;self.config[15,3]=-1;self.config[3,:3]=0,-9.81,0
      self.reading=np.zeros_like(e.stat)
      lab.buildError=''
      if self.job:activity.finish(self.job,'READY','Preview built')
     except Exception as exc:
      lab.buildError=str(exc)
      if self.job:activity.finish(self.job,'ERROR',str(exc))
     finally:self.job=None
   if self.model is None:
    lab.motion='Building design...' if self.job else 'Waiting for a valid design'
    return False
   model=self.model;a=model.mesh
   e.params[:]=self.config;e.params[0,:2]=lab.hz,lab.volts
   if lab.reset:
    model.reset();self.reading=np.zeros_like(e.stat);lab.reset=False
   if lab.animate and model.b==lab.b:self.reading=model.run(16)
   v=self.reading[0]
   lab.motion=('GPU    %.2f ms    /    cone %+.2f mm    /    %+.1f Pa'%(model.tick/48,1000*v[6],v[2])) if model.b==lab.b else 'Previous mesh    /    release slider to rebuild'
   if self.job:lab.motion='Building '+(lab.b.alias or lab.b.print_file or lab.b.name)+'...   /   previous mesh'
   elif lab.buildError:lab.motion='Previous mesh   /   check design'
   reach=.5*max(np.ptp(a.p,axis=0)) if model.b.printed else max(a.W,a.H,a.D)
   k=min(1.,2048/pw,1280/ph)
   # Fit the rest mesh inside the clear part of the designer at the
   # selected angle. Damage and movement never drive the preview zoom.
   pivot=.5*(a.p.min(0)+a.p.max(0))
   cfg=camera(pivot,lab.yaw,lab.pitch,0,int(k*pw),int(k*ph),0,9 if lab.cut else 34 if model.b.bare or model.b.family=='opposed' else 8)
   right,up,forward=cfg[1:4,:3]
   x,y,z=((a.p-pivot)@cfg[1:4,:3].T).T
   half=.46*lab.clear_width*pw/ph
   lens=cfg[3,3]
   dist=max(np.max(abs(x)/(lens*half)-z),np.max((y/lens+.105*z)/.23),np.max((-y/lens-.105*z)/.25))/lab.zoom
   cfg[0,:3]-=dist*(forward+up*(.105*lens))
   cfg[4,0]=model.b.cone+model.b.film_flag;cfg[4,3]=0
   cfg[5]=pw,ph,.84,1 if 'srgb' in fmt else 1/2.2
   r.fumes.step(enc,self.reading)
   r.draw(enc,np.vstack([cfg,[[0,0,0,model.b.roll],[model.b.panel,1.5*reach,model.b.finish if model.b.panel<4 else 0,0]]]),True,slot)
   return True
  finally:e.params[:]=saved

