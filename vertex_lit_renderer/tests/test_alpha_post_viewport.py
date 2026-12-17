"""Native viewport depth overlap and live toggle regression."""
import bpy,pathlib,importlib.util,json,traceback,numpy as np,gpu
spec=importlib.util.spec_from_file_location('depth_fixture',pathlib.Path(__file__).with_name('test_parallax_sun.py'))
f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
from vertex_lit_renderer import engine,material_shader
original=engine.VertexLitEngine.view_draw
stage=0;frames=0;pending=False;done=False;captures=[]
def finish(error=None):
 global done
 if done:return
 done=True;(f.f.out/'alpha_post_viewport.json').write_text(json.dumps({'pass':error is None,'error':error}));bpy.ops.wm.quit_blender()
def change():
 global stage,frames,pending
 stage+=1;frames=0;pending=False
 s=bpy.context.scene.vertex_lit
 s.use_outline=s.use_cavity=s.use_ao=(stage==1)
def draw(self,context,dg):
 global frames,pending
 try:
  original(self,context,dg)
  if done or pending or self._geo_pending or self._mat_pending:return
  frames+=1
  if frames<4:return
  p=material_shader.get_program(m);assert not p['failed'],p['error']
  w,h=context.region.width,context.region.height;b=gpu.state.active_framebuffer_get().read_color(0,0,w,h,4,0,'FLOAT');b.dimensions=w*h*4
  px=np.asarray(b).reshape(h,w,4).copy();assert np.isfinite(px).all()
  if stage==1:
   diff=abs(px-captures[0])[:,:,:3].max(axis=2)
   # The card covers the cube. Its right half is opaque, left half clear.
   left=diff[:, :w//2-5];right=diff[:,w//2+5:]
   assert (left>.02).sum()>50
   assert (right>.02).sum()==0, (right>.02).sum()
  captures.append(px);pending=True
  if stage<1:bpy.app.timers.register(change,first_interval=.1)
  else:bpy.app.timers.register(lambda:finish(),first_interval=.1)
 except Exception:
  error=traceback.format_exc();bpy.app.timers.register(lambda:finish(error),first_interval=.1)
engine.VertexLitEngine.view_draw=draw
def begin():
 global ob,m,n,cube
 ob,m,n=f.setup();n.depth=0
 s=bpy.context.scene.vertex_lit;s.use_outline=s.use_cavity=s.use_ao=False
 bpy.ops.mesh.primitive_cube_add(size=.9,location=(0,0,.2))
 bpy.ops.mesh.primitive_plane_add(size=4,location=(0,0,1))
 mat=bpy.data.materials.new('Cutout');mat.use_nodes=True;bpy.context.object.data.materials.append(mat)
 t=mat.node_tree;tex=t.nodes.new('ShaderNodeTexImage')
 im=bpy.data.images.new('Mask',width=256,height=256,alpha=True,float_buffer=True)
 im.pixels[:]=([0,1,0,0]*128+[0,1,0,1]*128)*256;im.update();tex.image=im;tex.interpolation='Closest'
 t.links.new(tex.outputs['Alpha'],t.nodes.get('Principled BSDF').inputs['Alpha'])
 for a in bpy.context.screen.areas:
  if a.type=='VIEW_3D':
   a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.overlay.show_overlays=False;a.spaces.active.shading.type='RENDERED'
 bpy.app.timers.register(pump,first_interval=.15)
def pump():
 if done:return
 for a in bpy.context.screen.areas:a.tag_redraw()
 return .15
bpy.app.timers.register(begin,first_interval=.5)
bpy.app.timers.register(lambda:finish('timeout') if not done else None,first_interval=45)




