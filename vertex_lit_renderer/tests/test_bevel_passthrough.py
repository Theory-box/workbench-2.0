"""GPU regression: unsupported bevel must preserve color and normal chains."""
import bpy, pathlib, importlib.util, json, traceback

path = pathlib.Path(__file__).with_name('test_parallax_render.py')
(path.resolve().parents[2].parent/'work').mkdir(exist_ok=True)
spec = importlib.util.spec_from_file_location('fixture', path)
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)

def run():
    result = {}
    try:
        ob, mat, par, scale, offset = f.setup()
        tree = mat.node_tree
        tree.nodes.remove(par)
        principled = tree.nodes.get('Principled BSDF')
        s = bpy.context.scene.vertex_lit
        s.hemi_intensity = .2
        s.sun_intensity = 1
        s.sun_elevation = .7
        s.sun_azimuth = -1.57
        baseline = f.render('bevel_baseline', mat)
        bevel = tree.nodes.new('ShaderNodeBevel')
        tree.links.new(bevel.outputs['Normal'], principled.inputs['Normal'])
        for muted in (False, True):
            bevel.mute = muted
            actual = f.render('bevel_passthrough', mat)
            error = float(abs(actual-baseline).max())
            result['muted_'+str(muted)] = error
            assert error < 1e-5, result
        bevel.mute = False
        bump = tree.nodes.new('ShaderNodeBump')
        bump.inputs['Distance'].default_value = .2
        tree.links.new(tree.nodes.get('Gradient Texture').outputs['Fac'], bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'], principled.inputs['Normal'])
        expected = f.render('bevel_bump_direct', mat)
        tree.links.new(bump.outputs['Normal'], bevel.inputs['Normal'])
        tree.links.new(bevel.outputs['Normal'], principled.inputs['Normal'])
        actual = f.render('bevel_bump_chain', mat)
        error = float(abs(actual-expected).max())
        result['connected_normal'] = error
        assert error < 1e-5, result
        result['pass'] = True
    except Exception:
        result['error'] = traceback.format_exc()
    (f.out/'bevel.json').write_text(json.dumps(result, indent=2))
    print(result, flush=True)
    bpy.ops.wm.quit_blender()

if __name__ == '__main__':
    bpy.app.timers.register(run, first_interval=.5)
