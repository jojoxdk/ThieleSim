"""Offscreen Apply after preview, including an edit made before the next redraw."""
import os,sys
sys.path.insert(0,os.getcwd())
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
canvas.draw()
for live in (False,True):
 if active.live!=live:switch_mode(live)
 if not live:active.cut_spider()
 for _ in range(3):active.run(48)
 before=[bytes(q.read_buffer(x)) for x in (state,stats,cuts,grid)]
 ticks=active.tick
 edit_active();start=time.perf_counter();canvas.draw()
 assert draft.model.mesh is active.mesh and draft.model.friction is not active.friction
 assert not draft.model.live and draft.model is not active
 print("Open matching preview ms",round((time.perf_counter()-start)*1000,2),flush=True)
 boxbench.opened=False;close_draft()
 assert active.tick==ticks and active.live==live
 for buf0,ref in zip((state,stats,cuts,grid),before):assert bytes(q.read_buffer(buf0))==ref
 assert np.isfinite(active.run(48)).all()
for idx in [0,1,2,39,40]:
 boxbench.opened=True;boxbench.select(idx);canvas.draw()
 wait_for_preview()
 shown=draft.model;assert shown.tick>0
 boxbench.hz=73.;boxbench.volts=1.35
 begin=time.perf_counter()
 apply_design(persist=False)
 elapsed=time.perf_counter()-begin
 print('Apply',idx,round(elapsed*1e3,2),'ms',flush=True)
 assert active is shown and active.tick==0 and np.allclose(params[0,:2],[73,1.35])
 assert np.array_equal(np.frombuffer(q.read_buffer(state),'f').reshape(-1,16),active.initial)
 result=active.run(96)
 assert result[334,5]>0 and result[73,2]==0
boxbench.opened=True;boxbench.select(40);canvas.draw()
wait_for_preview()
shown=draft.model
boxbench.b=boxbench.replace(shown.b,cone=3 if shown.b.cone!=3 else 0)
apply_design(persist=False)
assert active is not shown and active.b==boxbench.b and active.tick==0
assert active.run(96)[334,5]>0
canvas.close()
print('PASS')
