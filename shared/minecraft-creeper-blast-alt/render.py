import bpy, sys, time, os
a=sys.argv[sys.argv.index('--')+1:]
out=a[0]; spec=a[1]; samples=int(a[2]); res=int(a[3]) if len(a)>3 else 100
HERE=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=os.environ.get('OUT',HERE+'/out')+'/scene.blend')
s=bpy.context.scene
s.cycles.samples=samples
s.render.resolution_x=int(os.environ.get("RX","960")); s.render.resolution_y=int(os.environ.get("RY","540")); s.render.resolution_percentage=res
os.makedirs(out,exist_ok=True)
frames=[]
for part in spec.split(','):
    if '-' in part:
        x,y=part.split('-'); frames+=list(range(int(x),int(y)+1))
    else: frames.append(int(part))
for f in frames:
    p=f"{out}/{f:04d}.png"
    if os.path.exists(p) and os.environ.get('SKIP')=='1': continue
    s.frame_set(f); s.render.filepath=p
    t=time.time(); bpy.ops.render.render(write_still=True); print('FRAME',f,round(time.time()-t,1),flush=True)
