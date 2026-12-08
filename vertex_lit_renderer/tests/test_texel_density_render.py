"""Run with Blender --factory-startup --python this_file (GPU context required)."""
import bpy, sys, pathlib, json, traceback
import numpy as np
repo = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(repo))
import vertex_lit_renderer as addon
addon.register()
out = repo.parent / 'texel-density-tests'
out.mkdir(exist_ok=True)
def run():
    result = {}
    try:
        bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
        bpy.ops.mesh.primitive_plane_add(size=2)
        plane = bpy.context.object
        bpy.ops.object.camera_add(location=(0,0,5))
        sc=bpy.context.scene; sc.camera=bpy.context.object
        sc.camera.data.type='ORTHO'; sc.camera.data.ortho_scale=6
        sc.render.engine='VERTEX_LIT'; sc.render.resolution_x=128; sc.render.resolution_y=128; sc.render.resolution_percentage=100
        sc.render.image_settings.file_format='OPEN_EXR'
        s=sc.vertex_lit; s.view_mode='TEXEL_DENSITY'; s.supersampling='1'; s.aa_method='OFF'
        s.texel_width=1024; s.texel_height=1024; s.texel_target=512
        def check(name, expected):
            sc.render.filepath=str(out/(name+'.exr')); bpy.ops.render.render(write_still=True)
            im=bpy.data.images.load(sc.render.filepath,check_existing=False)
            px=np.array(im.pixels[:]).reshape(128,128,4); bpy.data.images.remove(im)
            center=px[60:68,60:68,:3].mean(axis=(0,1))
            assert np.allclose(center,expected,atol=.025),(name,center.tolist(),expected)
            result[name]=center.tolist()
        check('target',[0,1,0])
        plane.scale=(2,2,1); check('double_world_size',[0,0,1])
        plane.scale=(.5,.5,1); check('half_world_size',[1,0,0])
        plane.scale=(2,.5,1); check('nonuniform_same_area',[0,1,0])
        plane.scale=(1,1,1); sc.unit_settings.scale_length=.5; check('unit_scale',[1,0,0])
        sc.unit_settings.scale_length=1; s.texel_width=2048; s.texel_height=512; check('rectangular_same_area',[0,1,0])
        s.texel_target=1024; check('target_change',[0,0,1])
        s.texel_target=512
        for uv in plane.data.uv_layers.active.data: uv.uv*=2
        plane.data.update(); check('uv_edit',[1,0,0])
        s.use_ao=True; s.use_cavity=True; s.use_outline=True; check('effects_do_not_change_heatmap',[1,0,0])
        plane.data.uv_layers.remove(plane.data.uv_layers.active); plane.data.update(); check('missing_uv',[1,0,1])
        result['passed']=True
    except Exception:
        result['error']=traceback.format_exc()
    (out/'results.json').write_text(json.dumps(result,indent=2))
    bpy.ops.wm.quit_blender()
bpy.app.timers.register(run,first_interval=1)
