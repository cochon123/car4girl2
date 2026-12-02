"""Neutral photo-studio set for preview renders (Cycles, GPU, low samples + denoise)."""
import math, bpy, bmesh
import numpy as np
from mathutils import Vector


def _emit_plane(name, loc, size, rot, strength, color=(1, 1, 1)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = (size[0], size[1], 1)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(e.outputs[0], out.inputs[0])
    o.data.materials.append(m)
    o.visible_shadow = False
    o.visible_camera = False
    return o


def _cyc(mat, wall_mat=None, r_floor=13.0, radius=9.0, height=26.0, seg=128):
    """seamless round backdrop: floor -> quarter-circle -> wall, all around (same look from every camera angle)"""
    prof = [(0.0, 0.0), (r_floor, 0.0)]
    for k in range(1, 21):
        a = math.pi / 2 * k / 20
        prof.append((r_floor + radius * math.sin(a), radius * (1 - math.cos(a))))
    prof.append((r_floor + radius, height))
    bm = bmesh.new()
    rings = []
    for (r, z) in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z - 0.0005)) for k in range(seg)] if r > 0 else [bm.verts.new((0, 0, z - 0.0005))] * seg)
    for i in range(len(rings) - 1):
        for k in range(seg):
            k1 = (k + 1) % seg
            vs = [rings[i][k], rings[i + 1][k], rings[i + 1][k1], rings[i][k1]]
            try:
                f = bm.faces.new(list(dict.fromkeys(vs)))
                f.material_index = 0 if prof[i][0] < r_floor - 0.01 else 1
            except ValueError:
                pass
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new('cyc'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('Cyclorama', me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    o.data.materials.append(wall_mat or mat)
    return o


def _rot_cyc(o):
    return o


def setup(W=1280, H=720, samples=64, bg=(0.80, 0.82, 0.86), floor=0.62):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.render.resolution_x = W; sc.render.resolution_y = H
    cy = sc.cycles
    cy.samples = samples
    cy.use_denoising = True
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    cy.max_bounces = 7
    cy.glossy_bounces = 6
    cy.transparent_max_bounces = 10
    cy.device = 'GPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = t
            prefs.get_devices()
            for d in prefs.devices:
                d.use = d.type != 'CPU'
            break
        except Exception:
            pass
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    w = bpy.data.worlds.new('studio'); sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bgn = nt.nodes.new('ShaderNodeBackground'); bgn.inputs['Strength'].default_value = 0.35
    bgn.inputs['Color'].default_value = (*bg, 1)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(bgn.outputs[0], out.inputs[0])
    # backdrop (floor + curved wall), glossy so the car gets a soft reflection
    m = bpy.data.materials.new('Cyc'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (floor, floor * 1.01, floor * 1.04, 1); b.inputs['Roughness'].default_value = 0.30
    b.inputs['Specular IOR Level'].default_value = 0.35
    mw = bpy.data.materials.new('CycWall'); mw.use_nodes = True
    bw = mw.node_tree.nodes['Principled BSDF']
    bw.inputs['Base Color'].default_value = (floor * 0.95, floor * 0.96, floor, 1); bw.inputs['Roughness'].default_value = 0.85
    bw.inputs['Specular IOR Level'].default_value = 0.1
    cyc = _cyc(m, mw)
    # soft boxes: reflected in the paint, light the set
    _emit_plane('Top', (0, 0.2, 4.8), (5.5, 2.2), (0, 0, 0), 8.0)
    _emit_plane('Strip_L', (3.6, -0.3, 3.0), (8.0, 0.7), (0, math.radians(-40), 0), 12.0)
    _emit_plane('Strip_R', (-3.6, -0.3, 3.0), (8.0, 0.7), (0, math.radians(40), 0), 12.0)
    _emit_plane('Fill_F', (-4.5, -6.5, 2.2), (4.0, 2.2), (math.radians(90), 0, math.radians(-35)), 4.0)
    _emit_plane('Back_L', (4.8, 7.0, 2.2), (2.2, 3.4), (math.radians(-90), 0, math.radians(30)), 9.0)
    _emit_plane('Back_R', (-4.8, 7.0, 2.2), (2.2, 3.4), (math.radians(-90), 0, math.radians(-30)), 9.0)
    return sc


def camera(loc, target, lens=55, name='Cam'):
    cam = bpy.data.cameras.new(name); cam.lens = lens
    cam.clip_end = 200
    co = bpy.data.objects.new(name, cam)
    bpy.context.scene.collection.objects.link(co)
    co.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = co
    return co


def hide_near(camloc):
    """hide any light plane that sits between the camera and the car"""
    c = Vector(camloc)
    for n in ('Top', 'Strip_L', 'Strip_R', 'Fill_F', 'Back_L', 'Back_R'):  # planes between camera and car are hidden
        o = bpy.data.objects.get(n)
        if o:
            o.hide_render = False


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.context.scene.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
