# Orhun anıtları önizleme çekimleri: tools/blender/orhun_anitlar.py sonunda çağrılır (kendi başına çalıştırılmaz).
# Dört anıt yan yana, yanlarında 1,80 m'lik low-poly insan ölçüsü; nötr zemin, yumuşak gün ışığı. Her görünüşte
# kamera sabit kalır, anıtlar kendi orijinleri çevresinde döner (ön/arka/yan/üç çeyrek aynı dizilimde okunur).
# Bu sahne .blend'e kaydedilmez (kayıt önizlemeden önce yapılır).
import math
import os

import bpy
from mathutils import Vector

DIZILIM = {'KT': -3.6, 'BK': -1.0, 'T1': 0.9, 'T2': 1.9}
INSAN_X = 2.9


def _malzeme(ad, renk, puruz=1.0):
    m = bpy.data.materials.new(ad)
    try:
        m.use_nodes = True
    except (AttributeError, TypeError):
        pass
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*renk, 1.0)
    b.inputs['Roughness'].default_value = puruz
    return m


def _kutu(ad, merkez, boyut, malzeme, kol):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=merkez)
    o = bpy.context.active_object
    o.name = ad
    o.scale = boyut
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(malzeme)
    for c in o.users_collection:
        c.objects.unlink(o)
    kol.objects.link(o)
    return o


def _insan(kol):
    """1,80 m ölçü insanı: bacak 0,86, gövde 0,60, boyun + baş (tepe 1,80)."""
    m = _malzeme('M_Onizleme_Insan', (0.32, 0.09, 0.05))
    x = INSAN_X
    parca = [_kutu('Insan_bacak_sol', (x - 0.1, 0, 0.43), (0.14, 0.17, 0.86), m, kol),
             _kutu('Insan_bacak_sag', (x + 0.1, 0, 0.43), (0.14, 0.17, 0.86), m, kol),
             _kutu('Insan_govde', (x, 0, 1.16), (0.42, 0.24, 0.60), m, kol),
             _kutu('Insan_kol_sol', (x - 0.27, 0, 1.14), (0.10, 0.12, 0.62), m, kol),
             _kutu('Insan_kol_sag', (x + 0.27, 0, 1.14), (0.10, 0.12, 0.62), m, kol),
             _kutu('Insan_boyun', (x, 0, 1.51), (0.10, 0.10, 0.10), m, kol)]
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.125, location=(x, 0, 1.675))
    bas = bpy.context.active_object
    bas.name = 'Insan_bas'
    bas.data.materials.append(m)
    for c in bas.users_collection:
        c.objects.unlink(bas)
    kol.objects.link(bas)
    return parca + [bas]


def _bak(ob, hedef):
    ob.rotation_euler = (Vector(hedef) - ob.location).to_track_quat('-Z', 'Y').to_euler()


def onizle(anitlar, cikti):
    sc = bpy.context.scene
    kol = bpy.data.collections.new('Onizleme')
    sc.collection.children.link(kol)
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            continue
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'JPEG'   # PNG'nin ~1/6'sı; önizleme kanıt görseli, kayıpsız gerekmez
    sc.render.image_settings.quality = 90
    try:
        sc.eevee.taa_render_samples = 48
    except AttributeError:
        pass
    try:
        sc.view_settings.view_transform = 'Standard'   # albedo olduğu gibi: AgX taşı beyaza yakın soldurdu
    except TypeError:
        pass
    for bak in ('None',):
        try:
            sc.view_settings.look = bak
            break
        except TypeError:
            continue

    dunya = bpy.data.worlds.new('Onizleme_Gok')
    sc.world = dunya
    try:
        dunya.use_nodes = True
    except (AttributeError, TypeError):
        pass
    bg = next(n for n in dunya.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (0.58, 0.66, 0.78, 1.0)
    bg.inputs['Strength'].default_value = 0.45

    zemin = _malzeme('M_Onizleme_Zemin', (0.30, 0.28, 0.24))
    bpy.ops.mesh.primitive_plane_add(size=80.0, location=(0, 0, 0))
    z = bpy.context.active_object
    z.name = 'Onizleme_Zemin'
    z.data.materials.append(zemin)
    for c in z.users_collection:
        c.objects.unlink(z)
    kol.objects.link(z)
    _insan(kol)

    gunes_v = bpy.data.lights.new('Onizleme_Gunes', 'SUN')
    gunes_v.energy = 2.4
    gunes_v.angle = math.radians(4.0)
    gunes = bpy.data.objects.new('Onizleme_Gunes', gunes_v)
    kol.objects.link(gunes)
    gunes.rotation_euler = Vector((0.45, 0.75, -0.62)).to_track_quat('-Z', 'Y').to_euler()

    kam_v = bpy.data.cameras.new('Onizleme_Kamera')
    kam = bpy.data.objects.new('Onizleme_Kamera', kam_v)
    kol.objects.link(kam)
    sc.camera = kam

    for kod, nesneler in anitlar.items():
        for o in nesneler:
            o.location.x = DIZILIM[kod]

    def dondur(aci):
        for kod, nesneler in anitlar.items():
            for o in nesneler:
                o.rotation_euler = (0.0, 0.0, math.radians(aci))

    cx = -0.85
    gorunus = [
        ('01-on', 0, (cx, -13.5, 2.0), (cx, 0, 1.9), 50),
        ('02-arka', 180, (cx, -13.5, 2.0), (cx, 0, 1.9), 50),
        ('03-yan', -90, (cx, -13.5, 2.0), (cx, 0, 1.9), 50),
        ('04-uc-ceyrek', -35, (cx, -12.5, 3.4), (cx, 0, 1.6), 50),
        ('05-atli-goz', -30, (cx - 5.0, -15.0, 2.5), (cx, 0, 1.7), 35),
        ('06-yakin-yazit', 0, (-3.6 + 0.15, -1.25, 1.95), (-3.6 + 0.15, -0.2, 1.95), 50),
        ('07-kaplumbaga', 145, (-2.3, -6.8, 1.7), (-2.3, 0, 0.55), 45),
    ]
    yollar = []
    for ad, aci, konum, hedef, lens in gorunus:
        dondur(aci)
        kam.location = konum
        kam_v.lens = lens
        _bak(kam, hedef)
        sc.render.filepath = os.path.join(cikti, ad + '.jpg')
        bpy.ops.render.render(write_still=True)
        yollar.append(sc.render.filepath)
    print('[orhun] önizleme: ' + ', '.join(os.path.basename(y) for y in yollar))
    return yollar
