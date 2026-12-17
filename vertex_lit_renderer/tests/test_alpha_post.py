import bpy, pathlib, importlib.util, numpy as np, traceback
spec=importlib.util.spec_from_file_location('fixture',pathlib.Path(__file__).with_name('test_parallax_render.py'))
f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
def run():
 try:
  ob,m,n,*_=f.setup()
  sc=bpy.context.scene;sc.camera.location=(0,0,4);sc.camera.rotation_euler=(0,0,0)
  s=sc.vertex_lit;n.depth=0
  bpy.ops.mesh.primitive_cube_add(size=.9,location=(0,0,.2))
  bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,1))
  leaf=bpy.context.object;mat=bpy.data.materials.new('Leaves');mat.use_nodes=True;leaf.data.materials.append(mat)
  t=mat.node_tree;bs=t.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.1,.9,.1,1)
  value=t.nodes.new('ShaderNodeValue');t.links.new(value.outputs[0],bs.inputs['Alpha'])
  def sample(alpha,fx):
   value.outputs[0].default_value=alpha
   s.use_outline=s.use_cavity=s.use_ao=fx
   return f.render('alpha_post',m)[65:191,65:191,:3]
  delta=[sample(a,True)-sample(a,False) for a in (0.,.5,1.)]
  print('EFFECT DELTAS', [float(abs(d).max()) for d in delta],flush=True)
  assert abs(delta[0]).max()>.04 and abs(delta[2]).max()<.002
  assert abs(delta[1]-.5*delta[0]).max()<.005
  s.aa_method='FXAA';assert np.isfinite(sample(.5,True)).all()
  print('ALPHA PASS',flush=True)
 except Exception:traceback.print_exc()
 bpy.ops.wm.quit_blender()
bpy.app.timers.register(run,first_interval=.5)
