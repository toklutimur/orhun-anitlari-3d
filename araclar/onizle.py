# Anıt başına önizleme çekimi: anitlar/<anit>/<anit>.blend açılır, betikler/orhun_onizleme.py'deki ışık, zemin,
# malzeme ve 1,80 m insan ölçüsü yardımcılarıyla aynı görünümde iki kare çekilir (önden, üç çeyrek).
# .blend'e kaydedilmez.
#
#   blender.exe --background --python araclar/onizle.py
import importlib.util
import math
import os

import bpy
from mathutils import Vector

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANITLAR = ['kul-tigin', 'bilge-kagan', 'tonyukuk-1', 'tonyukuk-2']


def yardimci():
    spec = importlib.util.spec_from_file_location('orhun_onizleme', os.path.join(KOK, 'betikler', 'orhun_onizleme.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cek(dosya):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(KOK, 'anitlar', dosya, dosya + '.blend'))
    mod = yardimci()
    sc = bpy.context.scene
    anit = [o for o in sc.objects if o.type == 'MESH' and not o.name.startswith('UCX_')]
    for o in sc.objects:
        if o.name.startswith('UCX_'):
            o.hide_render = True
    noktalar = [o.matrix_world @ Vector(c) for o in anit for c in o.bound_box]
    yuk = max(p.z for p in noktalar)
    yari_en = max(max(abs(p.x), abs(p.y)) for p in noktalar)

    kol = bpy.data.collections.new('Onizleme')
    sc.collection.children.link(kol)
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            continue
    sc.render.resolution_x, sc.render.resolution_y = 1200, 1200
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 90
    try:
        sc.eevee.taa_render_samples = 48
    except AttributeError:
        pass
    try:
        sc.view_settings.view_transform = 'Standard'
    except TypeError:
        pass
    try:
        sc.view_settings.look = 'None'
    except TypeError:
        pass

    dunya = bpy.data.worlds.new('Onizleme_Gok')
    sc.world = dunya
    try:
        dunya.use_nodes = True
    except (AttributeError, TypeError):
        pass
    bg = next(n for n in dunya.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (0.58, 0.66, 0.78, 1.0)
    bg.inputs['Strength'].default_value = 0.45

    zemin = mod._malzeme('M_Onizleme_Zemin', (0.30, 0.28, 0.24))
    bpy.ops.mesh.primitive_plane_add(size=80.0, location=(0, 0, 0))
    z = bpy.context.active_object
    z.data.materials.append(zemin)
    for c in z.users_collection:
        c.objects.unlink(z)
    kol.objects.link(z)
    mod.INSAN_X = yari_en + 0.7
    mod._insan(kol)

    gunes_v = bpy.data.lights.new('Onizleme_Gunes', 'SUN')
    gunes_v.energy = 2.4
    gunes_v.angle = math.radians(4.0)
    gunes = bpy.data.objects.new('Onizleme_Gunes', gunes_v)
    kol.objects.link(gunes)
    gunes.rotation_euler = Vector((0.45, 0.75, -0.62)).to_track_quat('-Z', 'Y').to_euler()

    kam_v = bpy.data.cameras.new('Onizleme_Kamera')
    kam_v.lens = 50
    kam = bpy.data.objects.new('Onizleme_Kamera', kam_v)
    kol.objects.link(kam)
    sc.camera = kam

    # Kare: anıt + insan; 50 mm kare kadrajda yarım görüş açısı ~19,8°.
    cx = mod.INSAN_X / 2
    kapsam = max(yuk, mod.INSAN_X + yari_en + 0.4) * 1.18
    d = (kapsam / 2) / math.tan(math.radians(19.8))
    for ad, aci, yukseklik in (('on', 0, 0.5), ('uc-ceyrek', -35, 0.75)):
        for o in anit:
            o.rotation_euler = (0.0, 0.0, math.radians(aci))
        kam.location = (cx, -d, yuk * yukseklik + 0.3)
        mod._bak(kam, (cx, 0, yuk * 0.47))
        sc.render.filepath = os.path.join(KOK, 'anitlar', dosya, f'onizleme-{ad}.jpg')
        bpy.ops.render.render(write_still=True)
        print('[onizle] yazildi', sc.render.filepath)


for a in ANITLAR:
    cek(a)
