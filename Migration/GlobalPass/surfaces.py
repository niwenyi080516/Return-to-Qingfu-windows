"""UE5.9 Global Surface Pass (fibres2): True triplanar world-aligned PBR micro/macro detail,
camera-distance aerial attenuation, clamped energy-conserving BaseColor, and subtle roughness variation.
Preserves all glTF normals, ORM, pigments, instance transforms, and collision."""
from pathlib import Path
import unreal as u, json, collections

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
folder = '/Game/Qingfu/GlobalSurfaces'
base = '/Game/Qingfu/PhysicalFinishV2'
world = '/Game/Qingfu/Maps/CampusDesktop_Blender_PhysicalFinish'
TAG = 'fibres2'

A = u.EditorAssetLibrary
E = u.MaterialEditingLibrary
P = u.MaterialProperty

loaded = u.EditorLoadingAndSavingUtils.load_map(world)
assert loaded
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()

def need(v):
    if not v:
        raise RuntimeError('UE material operation failed')
    return v

if not A.does_asset_exist(folder + '/T_QF_Fibres'):
    t = u.AssetImportTask()
    t.filename = str(root / 'Migration/GlobalPass/T_QF_Fibres.png')
    t.destination_path = folder
    t.automated = True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])

texture = need(u.load_asset(folder + '/T_QF_Fibres'))
texture.set_editor_property('srgb', False)
texture.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_MASKS)
need(A.save_loaded_asset(texture, False))

def node(m, k, x, y, **kw):
    n = need(E.create_material_expression(m, getattr(u, 'MaterialExpression' + k), x, y))
    for name, v in kw.items():
        n.set_editor_property(name, v)
    return n

def link(a, p, b, q):
    need(E.connect_material_expressions(a, p, b, q))

def mask(m, src, r, g, b, x, y):
    cm = node(m, 'ComponentMask', x, y, r=r, g=g, b=b, a=False)
    link(src, '', cm, '')
    return cm

def sample_uv(m, uv_node, period, channel, x, y):
    sc = node(m, 'Multiply', x, y, const_b=1.0 / period)
    link(uv_node, '', sc, 'A')
    sp = node(m, 'TextureSample', x + 210, y, texture=texture,
              sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    link(sc, '', sp, 'UVs')
    return sp, channel

def triplanar_scalar(m, wp, wx, wy, wz, period, channel, y0):
    uv_xy = mask(m, wp, True, True, False, -2100, y0)
    uv_xz = mask(m, wp, True, False, True, -2100, y0 + 210)
    uv_yz = mask(m, wp, False, True, True, -2100, y0 + 420)
    s_xy, c_xy = sample_uv(m, uv_xy, period, channel, -1860, y0)
    s_xz, c_xz = sample_uv(m, uv_xz, period, channel, -1860, y0 + 210)
    s_yz, c_yz = sample_uv(m, uv_yz, period, channel, -1860, y0 + 420)
    t_xy = node(m, 'Multiply', -1380, y0); link(s_xy, c_xy, t_xy, 'A'); link(wz, '', t_xy, 'B')
    t_xz = node(m, 'Multiply', -1380, y0 + 210); link(s_xz, c_xz, t_xz, 'A'); link(wy, '', t_xz, 'B')
    t_yz = node(m, 'Multiply', -1380, y0 + 420); link(s_yz, c_yz, t_yz, 'A'); link(wx, '', t_yz, 'B')
    add1 = node(m, 'Add', -1160, y0 + 100); link(t_xy, '', add1, 'A'); link(t_xz, '', add1, 'B')
    add2 = node(m, 'Add', -960, y0 + 220); link(add1, '', add2, 'A'); link(t_yz, '', add2, 'B')
    return add2

def layer(m, turf=False):
    if str(A.get_metadata_tag(m, 'DetailPass')) == TAG:
        return
    old = need(E.get_material_property_input_node(m, P.MP_BASE_COLOR))
    pin = str(E.get_material_property_input_node_output_name(m, P.MP_BASE_COLOR))
    old_pin = '' if pin == 'None' else pin

    wp = node(m, 'WorldPosition', -2900, -2500)

    # Camera distance fade for broad macro term (attenuates past 100m so aerials never grid-tile)
    cam = node(m, 'CameraPositionWS', -2900, -3100)
    dist = node(m, 'Distance', -2650, -3050)
    link(wp, '', dist, 'A'); link(cam, '', dist, 'B')
    d_sub = node(m, 'Subtract', -2430, -3050, const_b=3000.0)
    link(dist, '', d_sub, 'A')
    d_div = node(m, 'Multiply', -2220, -3050, const_b=1.0 / 15000.0)
    link(d_sub, '', d_div, 'A')
    d_sat = node(m, 'Saturate', -2020, -3050)
    link(d_div, '', d_sat, '')
    dist_fade = node(m, 'LinearInterpolate', -1800, -3050, const_a=1.0, const_b=0.45 if turf else 0.35)
    link(d_sat, '', dist_fade, 'Alpha')

    if turf:
        uv_xy = mask(m, wp, True, True, False, -2100, -2500)
        s_small, c_small = sample_uv(m, uv_xy, 155.0, 'R', -1860, -2620)
        s_large, c_large = sample_uv(m, uv_xy, 2850.0, 'B', -1860, -2280)
        small_src, small_pin = s_small, c_small
        large_src, large_pin = s_large, c_large
        g_detail, g_broad = 0.42, 0.22
    else:
        # True 3-way triplanar weights from abs(VertexNormalWS)^4
        vn = node(m, 'VertexNormalWS', -2900, -1900)
        an = node(m, 'Abs', -2680, -1900); link(vn, '', an, '')
        pw = node(m, 'Power', -2480, -1900, const_exponent=4.0); link(an, '', pw, 'Base')
        px = mask(m, pw, True, False, False, -2260, -2060)
        py = mask(m, pw, False, True, False, -2260, -1900)
        pz = mask(m, pw, False, False, True, -2260, -1740)
        s1 = node(m, 'Add', -2040, -1980); link(px, '', s1, 'A'); link(py, '', s1, 'B')
        s2 = node(m, 'Add', -1860, -1900); link(s1, '', s2, 'A'); link(pz, '', s2, 'B')
        s_safe = node(m, 'Add', -1680, -1900, const_b=0.0001); link(s2, '', s_safe, 'A')
        wx = node(m, 'Divide', -1480, -2060); link(px, '', wx, 'A'); link(s_safe, '', wx, 'B')
        wy = node(m, 'Divide', -1480, -1900); link(py, '', wy, 'A'); link(s_safe, '', wy, 'B')
        wz = node(m, 'Divide', -1480, -1740); link(pz, '', wz, 'A'); link(s_safe, '', wz, 'B')

        small_src = triplanar_scalar(m, wp, wx, wy, wz, 87.0, 'G', -2760)
        large_src = triplanar_scalar(m, wp, wx, wy, wz, 917.0, 'B', -1480)
        small_pin, large_pin = '', ''
        g_detail, g_broad = 0.28, 0.16

    def term(a, p, gain, y):
        center = node(m, 'Subtract', -740, y, const_b=0.5)
        link(a, p, center, 'A')
        mul = node(m, 'Multiply', -540, y, const_b=gain)
        link(center, '', mul, 'A')
        return mul

    detail = term(small_src, small_pin, g_detail, -2520)
    broad_raw = term(large_src, large_pin, g_broad, -2180)
    broad = node(m, 'Multiply', -350, -2180)
    link(broad_raw, '', broad, 'A'); link(dist_fade, '', broad, 'B')

    delta = node(m, 'Add', -180, -2360)
    link(detail, '', delta, 'A'); link(broad, '', delta, 'B')
    white = node(m, 'Add', 10, -2360, const_b=1.0)
    link(delta, '', white, 'A')
    tint = node(m, 'Multiply', 200, -2300)
    link(old, old_pin, tint, 'A'); link(white, '', tint, 'B')
    # Clamp BaseColor to physical albedo bounds (never exceed linear 0.94)
    bc_clamp = node(m, 'Clamp', 390, -2300, min_default=0.01, max_default=0.94)
    link(tint, '', bc_clamp, '')
    need(E.connect_material_property(bc_clamp, '', P.MP_BASE_COLOR))

    # Subtle micro-roughness breakup on surfaces that already expose a Roughness input
    old_r = E.get_material_property_input_node(m, P.MP_ROUGHNESS)
    if old_r:
        r_pin = str(E.get_material_property_input_node_output_name(m, P.MP_ROUGHNESS))
        r_pin = '' if r_pin == 'None' else r_pin
        r_delta = node(m, 'Multiply', 10, -2060, const_b=-0.16 if turf else -0.18)
        link(delta, '', r_delta, 'A')
        r_add = node(m, 'Add', 200, -2060)
        link(old_r, r_pin, r_add, 'A'); link(r_delta, '', r_add, 'B')
        r_clamp = node(m, 'Clamp', 390, -2060, min_default=0.52 if turf else 0.35, max_default=0.98)
        link(r_add, '', r_clamp, '')
        need(E.connect_material_property(r_clamp, '', P.MP_ROUGHNESS))

    for usage in [u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, u.MaterialUsage.MATUSAGE_NANITE]:
        E.set_base_material_usage(m, usage, True)
    E.recompile_material(m)
    A.set_metadata_tag(m, 'DetailPass', TAG)
    need(A.save_loaded_asset(m, False))

# First pass: collect target material instances in the level
plan = json.loads((root / 'Migration/world_finishes_plan.json').read_text())['variants']
counts = collections.Counter()
targets = {}
for a in actors:
    for c in a.get_components_by_class(u.StaticMeshComponent):
        if not c.get_editor_property('static_mesh'):
            continue
        for m in c.get_materials():
            if not m:
                continue
            n = m.get_name()
            if n.startswith('QFS_Turf_'):
                kind = 'Pitch'
            elif n.startswith('MI_Mineral_'):
                v = plan[n.split('_')[-1]]
                if v['originalRough'] < 0.65 or v['originalMetal'] > 0.1 or v['baseTexture'] or not v['normal']:
                    continue
                kind = 'Masonry'
            else:
                continue
            targets[m.get_path_name()] = (m.get_path_name(), kind)
            counts[kind] += 1

# Unload the heavy campus level to Entry map before editing/recompiling materials and 765 MIs
# so D3D12 does not trigger 765 UpdateAllPrimitiveSceneInfos GPU rebuilds.
assert u.EditorLoadingAndSavingUtils.load_map('/Engine/Maps/Entry')

parents = {}
def parent(src, kind):
    if src.get_path_name().startswith(folder + '/'):
        return src
    key = (src.get_path_name(), kind)
    if key in parents:
        return parents[key]
    path = folder + '/' + kind + '_' + src.get_name()
    m = u.load_asset(path) if A.does_asset_exist(path) else need(A.duplicate_asset(src.get_path_name(), path))
    if isinstance(m, u.MaterialInstanceConstant):
        E.set_material_instance_parent(m, parent(src.get_editor_property('parent'), kind))
        E.update_material_instance(m)
        need(A.save_loaded_asset(m, False))
    else:
        layer(m, kind == 'Pitch')
    parents[key] = m
    return m

for name in ['M_Default_SG', 'M_Default_VG']:
    layer(need(u.load_asset(base + '/Masters/' + name)))
for part in ['Bed', 'Face', 'Cap']:
    layer(need(u.load_asset('/Game/Qingfu/Blender/Siteworks/Shared/M_Tint_QFS_Curb_' + part)))

for m_path, kind in targets.values():
    m = need(u.load_asset(m_path))
    new = parent(m.get_editor_property('parent'), kind)
    E.set_material_instance_parent(m, new)
    E.update_material_instance(m)
    need(A.save_loaded_asset(m, False))

loaded = u.EditorLoadingAndSavingUtils.load_map(world)
assert loaded
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
sun, = [a for a in actors if isinstance(a, u.DirectionalLight)]
c = sun.get_component_by_class(u.DirectionalLightComponent)
sun.modify(); c.modify()
c.set_editor_property('contact_shadow_length_in_ws', True)
c.set_editor_property('contact_shadow_length', 4.5)
need(u.EditorLoadingAndSavingUtils.save_map(loaded, world))
(root / 'Saved/surfaces-result.json').write_text(json.dumps(dict(
    tag=TAG,
    slots=counts,
    instances=len(targets),
    parent_paths=[x.get_path_name() for x in parents.values()],
    contact_shadow_length_cm=4.5
), indent=2))
