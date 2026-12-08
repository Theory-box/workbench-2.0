# Texel-density view

Choose **View Mode > Texel Density** in Workbench 2.0. Set Bake Width/Height to the intended bake image dimensions, then Target (px/m). This is a manual resolution shared across objects, not automatic material image detection.

- Green: target density.
- Blue: half the target or lower.
- Red: twice the target or higher.
- Magenta: missing or zero-area UVs.

The render UV map is used (camera icon in Mesh Data > UV Maps), falling back to the active UV map. The panel names the selected object's map. Scene Unit Scale converts Blender units to metres. Object transforms and instances contribute their world-space area. No UVs, materials, or scene geometry are modified.

Density is the square root of UV pixel area divided by world surface area, measured per visible triangle using GPU derivatives. Nonuniform scaling is accounted for by area; this is not a UV stretching or overlap diagnostic. Overlapping islands can have valid density but still be unsuitable for baking. Different bake image sizes per object, named-UV selection overrides, and UDIM per-tile resolutions are not included in this first version.

Lighting, AO, cavity, outline, contact shadows, and viewport color management do not color the diagnostic. Final renders still follow Blender's output color-management settings; use the viewport or linear EXR for numeric comparisons.

Validation: `tests/test_texel_density_render.py` runs in a factory-startup Blender UI process with a GPU context and checks rendered pixel colors for resolution, world scale, unit scale, UV edits, missing UVs, and effect isolation. `test_view_modes_render.py` and `test_view_modes_viewport.py` check switching through all modes.
