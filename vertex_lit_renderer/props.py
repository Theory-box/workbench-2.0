import bpy


def _view_attr_update(self, context):
    # Selecting a different colour attribute needs a re-extraction of the vertex colours.
    try:
        from . import engine
        engine._FORCE_REEXTRACT = True
    except Exception:
        pass
    try:
        for area in context.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()
    except Exception:
        pass


def _view_mode_update(self, context):
    """Per-view-mode memory: each mode remembers its own effect toggles. Depth & Normal
    start with everything off (pure passes); switching away/back restores each mode's state."""
    import json
    keys = ('use_ao', 'use_cavity', 'use_outline', 'use_shadows', 'aa_method')
    try:
        mem = json.loads(self.vm_memory) if self.vm_memory else {}
    except Exception:
        mem = {}
    prev = self.vm_prev or 'TEXTURED'
    new = self.view_mode
    if prev == new:
        return
    mem[prev] = {k: getattr(self, k) for k in keys}   # save the mode we're leaving
    if new in mem:
        for k, val in mem[new].items():
            try: setattr(self, k, val)
            except Exception: pass
    elif new in ('DEPTH', 'NORMAL', 'TEXEL_DENSITY'):
        self.use_ao = False; self.use_cavity = False; self.use_outline = False
        self.use_shadows = False; self.aa_method = 'OFF'
    self.vm_memory = json.dumps(mem)
    self.vm_prev = new


class VertexLitSettings(bpy.types.PropertyGroup):
    quick_enabled: bpy.props.BoolProperty(name="Quick Mode", default=True,
        description="Enable selected viewport quick settings without changing their individual choices")

    lightmap_intensity: bpy.props.FloatProperty(name="Lightmap Intensity", default=1.0,
        min=0.0, soft_max=2.0, description="Global multiplier for baked lightmap lighting; updates without rebaking")

    quick_navigation: bpy.props.BoolProperty(name="Quick Navigation", default=False,
        description="Temporarily disable parallax during viewport navigation, transforms, Edit Mode geometry changes and viewport playback; restore about 0.067 seconds after movement stops. Final still and animation renders remain full quality")

    use_parallax: bpy.props.BoolProperty(
        name="Parallax", default=True,
        description="Enable material parallax, including depth intersections, height AO and sun self-shadowing")

    # ── Lighting ────────────────────────────────────────────────────────────
    use_key_light: bpy.props.BoolProperty(name="Key Light", default=True)
    use_sky_ground: bpy.props.BoolProperty(name="Sky / Ground", default=True)
    use_sun: bpy.props.BoolProperty(name="Sun", default=True)
    # Hemisphere fill: low-frequency sky/ground ambient. (Matcaps land here later.)
    hemi_intensity: bpy.props.FloatProperty(
        name="Sky/Ground", default=1.0, min=0.0, max=4.0,
        description="Hemisphere (sky/ground) intensity — 0 turns it off")
    sky_color: bpy.props.FloatVectorProperty(
        name="Sky", subtype='COLOR', default=(0.60, 0.68, 0.78),
        min=0.0, max=1.0, description="Hemisphere sky colour (upper)")
    ground_color: bpy.props.FloatVectorProperty(
        name="Ground", subtype='COLOR', default=(0.20, 0.18, 0.16),
        min=0.0, max=1.0, description="Hemisphere ground colour (lower)")

    # Directional sun — no object, no shadows. Height (elevation) + Angle (azimuth).
    sun_intensity: bpy.props.FloatProperty(
        name="Sun", default=1.0, min=0.0, max=10.0,
        description="Sun brightness — 0 turns it off")
    sun_color: bpy.props.FloatVectorProperty(
        name="Sun Color", subtype='COLOR', default=(1.0, 0.96, 0.90),
        min=0.0, max=1.0, description="Sun colour")
    sun_elevation: bpy.props.FloatProperty(
        name="Height", subtype='ANGLE', default=0.785398,  # 45 deg
        min=-1.5708, max=1.5708, description="Sun elevation above the horizon")
    sun_azimuth: bpy.props.FloatProperty(
        name="Angle", subtype='ANGLE', default=0.785398,  # 45 deg
        description="Sun compass direction (rotation around up)")
    # Sun shadows (directional shadow map, no light object)
    use_shadows: bpy.props.BoolProperty(
        name="Sun Shadows", default=False,
        description="Cast shadows from the sun (directional shadow map)")
    use_contact_shadows: bpy.props.BoolProperty(name="Contact Shadows", default=False,
        description="Short-range screen-space sun shadows; only visible opaque surfaces contribute")
    contact_length: bpy.props.FloatProperty(name="Trace Distance", default=0.2, min=0.001, soft_max=2.0, max=100.0, subtype='DISTANCE')
    contact_thickness: bpy.props.FloatProperty(name="Thickness", default=0.02, min=0.0001, soft_max=0.2, max=10.0, subtype='DISTANCE',
        description="Depth tolerance: lower to reduce false shadows, higher to catch thin geometry")
    quick_contact: bpy.props.BoolProperty(name="Quick", default=False,
        description="Use 8 contact-shadow steps during viewport movement; restore after 0.067 seconds idle. Final renders keep selected steps")
    contact_steps: bpy.props.IntProperty(name="Steps", default=24, min=8, max=64)
    quick_shadows: bpy.props.BoolProperty(name="Quick", default=False,
        description="Use 1024 sun shadows during viewport movement; restore after 0.067 seconds idle. Final renders keep selected resolution")
    shadow_resolution: bpy.props.EnumProperty(
        name="Shadow Res",
        items=[('1024', '1024', ''), ('2048', '2048', ''), ('4096', '4096', '')],
        default='2048')
    shadow_bias: bpy.props.FloatProperty(
        name="Bias", default=0.0004, min=0.0, max=0.02, precision=4,
        description="Depth bias to avoid shadow acne (normal-offset handles most of it, so "
                    "this can stay small)")
    shadow_softness: bpy.props.FloatProperty(
        name="Softness", default=1.5, min=0.0, max=8.0,
        description="Soft-edge width (PCF kernel spread)")
    shadow_distance: bpy.props.FloatProperty(
        name="Distance", default=25.0, min=1.0, max=1000.0,
        description="How far from the view shadows are drawn. Smaller = sharper shadows "
                    "(the shadow map fits this range)")

    # ── View Mode (Blender's "Color") ───────────────────────────────────────
    view_mode: bpy.props.EnumProperty(
        name="View Mode",
        items=[
            ('TEXTURED',  "Textured",  "Show materials / textures (live node graph)"),
            ('SOLID',     "Solid",     "Uniform color with optional material surface detail"),
            ('RANDOM',    "Random",    "A random colour per object or per material"),
            ('ATTRIBUTE', "Attribute", "Show the mesh colour attribute (vertex colours)"),
            ('NORMAL',    "Normal",    "Visualise surface normals as colour"),
            ('DEPTH',     "Depth",     "Visualise distance from the camera as greyscale"),
            ('TEXEL_DENSITY', 'Texel Density', 'Render UV texels per metre at the specified bake resolution'),
        ],
        default='TEXTURED',
        description="What surface colour to display",
        update=_view_mode_update)
    texel_width: bpy.props.IntProperty(name="Bake Width", default=2048, min=1, max=65536,
        description="Intended bake image width in pixels; does not change image or UV data")
    texel_height: bpy.props.IntProperty(name="Bake Height", default=2048, min=1, max=65536,
        description="Intended bake image height in pixels")
    texel_target: bpy.props.FloatProperty(name="Target (px/m)", default=512.0, min=0.01, soft_max=4096.0,
        description="Green at target; blue at half or less; red at double or more. Uses scene unit scale")
    vm_prev: bpy.props.StringProperty(default='TEXTURED')
    vm_memory: bpy.props.StringProperty(default='')
    splat_method: bpy.props.EnumProperty(name="Method", default='SURFEL',
        items=[('SURFEL',"Surfel","Sampling + local anisotropy (robust default; topology-independent)"),
               ('TRIANGLE',"Per-Triangle","One surfel per triangle (decimation-based; clean native-density meshes)"),
               ('UNIFORM',"Uniform","Round splats (simplest; fuzzy/spiky organic)")])
    splat_count: bpy.props.IntProperty(name="Splat Count", default=200000, min=1000, max=5000000,
        description="Target splats (Surfel/Uniform: samples; Per-Triangle: decimation target)")
    splat_color: bpy.props.EnumProperty(name="Color", default='TEXTURE',
        items=[('TEXTURE',"Texture","Material Base Color texture"),
               ('BASECOLOR',"Base Color","Flat material Base Color"),
               ('VERTEX',"Vertex Color","Active color attribute")])
    splat_size: bpy.props.FloatProperty(name="Splat Size", default=0.9, min=0.1, max=4.0)
    splat_flatness: bpy.props.FloatProperty(name="Flatness", default=0.15, min=0.02, max=1.0)
    splat_opacity: bpy.props.FloatProperty(name="Opacity", default=0.9, min=0.05, max=1.0)
    splat_bake: bpy.props.BoolProperty(name="Bake Simple Lighting", default=False)
    splat_hide_src: bpy.props.BoolProperty(name="Hide Source Mesh", default=False)
    splat_lit: bpy.props.BoolProperty(name="Scene Lighting", default=True,
        description="Light the splats with the scene sun / sky-ground / key light (vs raw albedo)")
    splat_compute: bpy.props.BoolProperty(name="Compute Pre-pass (experimental)", default=False,
        description="Project splats once per frame in a compute shader (faster; falls back automatically if unsupported)")
    splat_backface: bpy.props.BoolProperty(name="Backface Cull", default=False,
        description="Skip splats facing away from the camera (~2x fewer on solid objects; may cause see-through on thin/double-sided foliage)")
    splat_tile: bpy.props.BoolProperty(name="Tile Rasterizer (experimental, full-GPU)", default=False,
        description="Render splats with a full-GPU tile rasterizer + early-termination (much less overdraw). Falls back to billboards if unsupported")
    splat_unified: bpy.props.BoolProperty(name="Unified Sort (correct overlap)", default=True,
        description="Sort all splat clouds together into one global depth order so overlapping trees blend correctly. Falls back to per-cloud sorting if unavailable")
    splat_radix: bpy.props.BoolProperty(name="Radix Sort", default=True,
        description="Use the GPU radix sort instead of bitonic (needs GPU Sort on). Measured ~2.5x faster while the camera moves; falls back to bitonic automatically if it fails to build")
    splat_gpu_sort: bpy.props.BoolProperty(name="GPU Sort (experimental)", default=True,
        description="Sort splats on the GPU instead of the CPU (no CPU cost while orbiting). Keeps the fast hardware blend. Falls back to CPU sort if unsupported")
    splat_stochastic: bpy.props.BoolProperty(name="Stochastic Splats", default=True,
        description="Draw splats as many tiny random points instead of sorting and blending them. Much faster "
                    "with lots of splats (about 2x at 4M, 4-5x at 16M, 6x at 32M) and never mis-orders overlaps. "
                    "The image is slightly grainy while the view moves, then cleans up over about half a second "
                    "once it stops. Little or no gain below ~1M splats. Viewport only; F12 still sorts")
    splat_seed: bpy.props.IntProperty(name="Seed", default=0, min=0)
    splat_sigma: bpy.props.FloatProperty(name="Splat Softness", default=2.2, min=1.0, max=4.0)
    normal_space: bpy.props.EnumProperty(
        name="Normal Space",
        items=[('WORLD', "World", "World-space normals"),
               ('SCREEN', "Screen", "View/screen-space normals (like a tangent-less normal map)")],
        default='WORLD', description="Coordinate space for the Normal view")
    depth_auto: bpy.props.BoolProperty(
        name="Auto Contrast", default=True,
        description="Auto-fit the depth range so the nearest is black and farthest is white")
    random_mode: bpy.props.EnumProperty(
        name="Random By",
        items=[('OBJECT',   "Per Object",   "A colour per object"),
               ('MATERIAL', "Per Material", "A colour per material (shared objects match; "
                                            "multi-material objects get one colour per slot)")],
        default='OBJECT')
    depth_min: bpy.props.FloatProperty(
        name="Near", default=0.0, min=0.0, soft_max=100.0,
        description="Distance mapped to white")
    depth_max: bpy.props.FloatProperty(
        name="Far", default=20.0, min=0.01, soft_max=1000.0,
        description="Distance mapped to black")
    solid_color: bpy.props.FloatVectorProperty(
        name="Solid Color", subtype='COLOR', default=(1.0, 1.0, 1.0),
        min=0.0, max=1.0, description="Uniform surface color used by Solid view")
    solid_surface_detail: bpy.props.BoolProperty(
        name="Surface Detail", default=True,
        description="Keep material normals, bump, parallax and its self-shadowing in Solid view; disable for plain mesh shading")
    view_attribute: bpy.props.StringProperty(
        name="Attribute", default="",
        description="Colour attribute to display in Attribute view (blank = active)",
        update=_view_attr_update)

    # ── Background ──────────────────────────────────────────────────────────
    background_mode: bpy.props.EnumProperty(
        name="Background",
        items=[
            ('WORLD', "World", "Hemisphere sky/ground gradient"),
            ('COLOR', "Color", "A single flat colour"),
        ],
        default='WORLD',
        description="What to draw behind the scene")
    background_color: bpy.props.FloatVectorProperty(
        name="Background Color", subtype='COLOR', default=(0.05, 0.05, 0.05),
        min=0.0, max=1.0, description="Flat background colour")

    # ── Shading ─────────────────────────────────────────────────────────────
    backface_cull: bpy.props.BoolProperty(
        name="Backface Culling", default=True,
        description="Cull back faces globally. Turn off to render both sides of every face")
    # Camera key light: a headlamp that follows the view, added on top of the hemisphere.
    key_intensity: bpy.props.FloatProperty(
        name="Key Light", default=0.8, min=0.0, max=4.0,
        description="Intensity of the camera-following key light")

    # Object outline (screen-space)
    use_outline: bpy.props.BoolProperty(
        name="Outline", default=False,
        description="Draw an outline around objects (Workbench-style)")
    outline_size: bpy.props.FloatProperty(
        name="Outline Width", default=1.5, min=0.5, max=10.0,
        description="Outline thickness in pixels")
    outline_color: bpy.props.FloatVectorProperty(
        name="Outline Color", subtype='COLOR', size=4, default=(0.0, 0.0, 0.0, 1.0),
        min=0.0, max=1.0, description="Outline colour and opacity (alpha)")

    # Cavity World (SSAO): valley darkens crevices, ridge brightens exposed surfaces
    use_ao: bpy.props.BoolProperty(
        name="Cavity World", default=False,
        description="World-space cavity (SSAO): darken crevices (valley), brighten exposed (ridge)")
    ao_method: bpy.props.EnumProperty(name='Method', items=[('SSAO','Classic SSAO','Original AO'),('GTAO','XeGTAO (experimental)','GLSL adaptation of XeGTAO horizon integration with spatial denoising')], default='SSAO')
    ao_strength: bpy.props.FloatProperty(name="Valley", default=1.0, min=0.0, max=4.0)
    ao_ridge: bpy.props.FloatProperty(
        name="Ridge", default=0.0, min=0.0, max=4.0,
        description="World-space ridge: brighten convex, exposed surfaces (reverse AO)")
    ao_radius: bpy.props.FloatProperty(name="Distance", default=0.5, min=0.01, max=5.0)
    ao_bias: bpy.props.FloatProperty(name="Bias", default=0.02, min=0.0, max=0.5)
    quick_ao: bpy.props.BoolProperty(name="Quick", default=False,
        description="Use Low (16) AO samples during viewport movement; restore after 0.067 seconds idle. Final renders keep selected quality")
    ao_samples: bpy.props.EnumProperty(
        name="Quality",
        items=[('16', "Low (16)", "16 samples"),
               ('32', "Medium (32)", "32 samples"),
               ('64', "High (64)", "64 samples")],
        default='16', description="AO samples per pixel — higher is smoother but slower")

    # Cavity Screen (curvature): ridge brightens edges, valley darkens creases
    use_cavity: bpy.props.BoolProperty(
        name="Cavity Screen", default=False,
        description="Screen-space curvature: brighten convex edges (ridge), darken creases (valley)")
    cavity_ridge: bpy.props.FloatProperty(name="Ridge", default=1.0, min=0.0, max=4.0)
    cavity_valley: bpy.props.FloatProperty(name="Valley", default=1.0, min=0.0, max=4.0)

    # ── Settings ────────────────────────────────────────────────────────────
    aa_method: bpy.props.EnumProperty(
        name="Anti-Aliasing",
        items=[('OFF', "None", "No anti-aliasing"),
               ('FXAA', "FXAA", "Fast approximate anti-aliasing (post-process edge smoothing)")],
        default='FXAA',
        description="Edge anti-aliasing method")
    quick_supersampling: bpy.props.BoolProperty(name="Quick", default=False,
        description="Use 1x supersampling during viewport movement and playback; restore the selected level after 0.067 seconds idle. Final renders remain full quality")
    supersampling: bpy.props.EnumProperty(
        name="Supersampling",
        items=[('1', "1x (off)", "No supersampling"),
               ('1.5', "1.5x", "Render at 1.5x resolution and downscale"),
               ('2', "2x", "Render at 2x resolution and downscale — sharpest, slowest")],
        default='1',
        description="Render at higher resolution and downscale for smooth edges (SSAA)")
    bake_resolution: bpy.props.EnumProperty(
        name="Bake Size",
        items=[('512', "512", ""), ('1024', "1024", ""), ('2048', "2048", ""), ('4096', "4096", "")],
        default='1024',
        description="Resolution of the baked material image")

    # ── Hidden (kept for engine wiring; no UI) ──────────────────────────────
    energy_scale: bpy.props.FloatProperty(
        name="Light Energy Scale", default=0.01, min=0.0001, max=10.0)


def _material_ao_changed(self, context):
    self.update_tag()
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type in {'VIEW_3D', 'NODE_EDITOR', 'PROPERTIES'}:
                area.tag_redraw()


def register():
    bpy.utils.register_class(VertexLitSettings)
    bpy.types.Scene.vertex_lit = bpy.props.PointerProperty(type=VertexLitSettings)
    bpy.types.Material.vlr_scene_ao = bpy.props.FloatProperty(name='Scene AO', default=1.0, min=0.0, max=1.0, update=_material_ao_changed,
        description='Scene AO reception: 0 disables, 1 full strength. Separate from Height AO; still casts occlusion')
    bpy.types.Object.vlr_ao_exclude = bpy.props.BoolProperty(
        name="Exclude from Cavity World", default=False,
        description="This object won't cast or receive world cavity (AO)")
    bpy.types.Object.vlr_outline_exclude = bpy.props.BoolProperty(
        name="Exclude from Outline", default=False,
        description="This object won't get an outline")


def unregister():
    del bpy.types.Material.vlr_scene_ao
    del bpy.types.Object.vlr_ao_exclude
    del bpy.types.Object.vlr_outline_exclude
    del bpy.types.Scene.vertex_lit
    bpy.utils.unregister_class(VertexLitSettings)
