"""Run with blender -b --factory-startup --python-exit-code 1 -P this_file."""
from pathlib import Path
import sys
import tempfile

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import vertex_lit_renderer as addon

addon.register()
scene = bpy.context.scene
scene.render.engine = 'VERTEX_LIT'
scene.render.resolution_x = scene.render.resolution_y = 128
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 95
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_cube_add(size=1)
bpy.ops.object.camera_add(location=(0, 0, 3))
cam = scene.camera = bpy.context.object
cam.data.clip_start = 0.2
cam.data.clip_end = 20

with tempfile.TemporaryDirectory() as folder:
    def render(scale):
        cam.scale = (scale,) * 3
        scene.render.filepath = str(Path(folder) / 'frame.jpg')
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(scene.render.filepath, check_existing=False)
        try:
            return np.array(im.pixels[:]).reshape(128, 128, 4)[:, :, :3]
        finally:
            bpy.data.images.remove(im)

    reference = render(1)
    assert np.ptp(reference) > 0.02, 'Expected visible geometry'
    for scale in (30, 0.05):
        assert np.abs(render(scale) - reference).mean() < 0.002, scale
    cam.data.clip_start = 4
    assert np.abs(render(1) - reference).mean() > 0.005, 'Clip Start ignored'
    print('CAMERA SCALE PASS', bpy.app.version_string)
