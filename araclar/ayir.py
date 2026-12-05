# Ana .blend'i anıt başına dosyalara ayırır ve bu reponun düzenine göre doku yollarını düzeltir.
# Modelleme yapmaz: nesneler, malzeme ve çarpışma kabukları kaynak .blend'den olduğu gibi taşınır.
#
#   blender.exe --background --python araclar/ayir.py -- <kaynak assets_src klasörü>
#
# <kaynak> oyun reposundaki (Bozkır Okçusu) `assets_src/` klasörüdür: `blender/orhun-anitlar.blend`,
# `orhun/glb/*.glb` buradan okunur. Yazılanlar (bu repoda):
#   blend/orhun-anitlar.blend          ana dosya, dokular //../dokular/
#   anitlar/<anit>/<anit>.blend        yalnız o anıtın koleksiyonu (taş, varsa kaide, UCX kabukları)
#   anitlar/<anit>/<anit>.fbx          o .blend'den, üretici betikle (betikler/orhun_anitlar.py) aynı ayarlarla
#   anitlar/<anit>/<anit>.glb          kaynak glb; yalnız doku URI'si ../dokular/ -> ../../dokular/ (geometri baytı aynı)
import json
import os
import struct
import sys

import bpy

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOKU = os.path.join(KOK, 'dokular')
ANITLAR = {
    'kul-tigin': 'SM_Orkhon_KulTigin',
    'bilge-kagan': 'SM_Orkhon_BilgeKagan',
    'tonyukuk-1': 'SM_Orkhon_Tonyukuk_01',
    'tonyukuk-2': 'SM_Orkhon_Tonyukuk_02',
}


def dokulari_bagla(blend_yolu):
    """Görüntüleri bu reponun dokular/'ına, yazılacak .blend'e göre göreli (//...) bağla.
    save_as(relative_remap=True) mutlak yolu göreliye çevirmez; yol burada açıkça göreli yazılır."""
    for im in bpy.data.images:
        hedef = os.path.join(DOKU, os.path.basename(bpy.path.abspath(im.filepath)))
        im.filepath = '//' + os.path.relpath(hedef, os.path.dirname(blend_yolu)).replace('\\', '/')


def glb_yol_duzelt(kaynak, hedef):
    b = open(kaynak, 'rb').read()
    jlen = struct.unpack_from('<I', b, 12)[0]
    j = json.loads(b[20:20 + jlen].decode('utf-8'))
    geri = b[20 + jlen:]
    for im in j['images']:
        assert im['uri'].startswith('../dokular/'), im['uri']
        im['uri'] = '../' + im['uri']
    # Üretici betikle (glb_doku_bagla) aynı serileştirme.
    jb = json.dumps(j, separators=(',', ':'), ensure_ascii=False, sort_keys=True).encode('utf-8')
    jb += b' ' * ((4 - len(jb) % 4) % 4)
    toplam = 12 + 8 + len(jb) + len(geri)
    with open(hedef, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, toplam) + struct.pack('<II', len(jb), 0x4E4F534A) + jb + geri)


def main():
    kaynak = os.path.abspath(sys.argv[sys.argv.index('--') + 1])
    ana = os.path.join(KOK, 'blend', 'orhun-anitlar.blend')

    bpy.ops.wm.open_mainfile(filepath=os.path.join(kaynak, 'blender', 'orhun-anitlar.blend'))
    dokulari_bagla(ana)
    bpy.ops.wm.save_as_mainfile(filepath=ana, compress=True, relative_remap=False)
    print('[ayir] yazildi', ana)

    for dosya, kol_ad in ANITLAR.items():
        bpy.ops.wm.open_mainfile(filepath=ana)
        sc = bpy.context.scene
        for kol in list(bpy.data.collections):
            if kol.name != kol_ad:
                for o in list(kol.objects):
                    bpy.data.objects.remove(o, do_unlink=True)
                bpy.data.collections.remove(kol)
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
        dizin = os.path.join(KOK, 'anitlar', dosya)
        os.makedirs(dizin, exist_ok=True)
        yol = os.path.join(dizin, dosya + '.blend')
        dokulari_bagla(yol)
        bpy.ops.wm.save_as_mainfile(filepath=yol, compress=True, relative_remap=False)
        print('[ayir] yazildi', yol, sorted(o.name for o in bpy.data.objects))

        bpy.ops.object.select_all(action='DESELECT')
        for o in sc.objects:
            o.select_set(True)
        bpy.context.view_layer.objects.active = sc.objects[0]
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(dizin, dosya + '.fbx'), use_selection=True, object_types={'MESH'},
            axis_forward='-Z', axis_up='Y', apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE',
            mesh_smooth_type='FACE', use_mesh_modifiers=True, path_mode='RELATIVE', embed_textures=False,
            bake_anim=False, add_leaf_bones=False, use_custom_props=False)
        glb_yol_duzelt(os.path.join(kaynak, 'orhun', 'glb', dosya + '.glb'), os.path.join(dizin, dosya + '.glb'))


main()
