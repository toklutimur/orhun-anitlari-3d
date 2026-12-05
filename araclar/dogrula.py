# Repo doğrulaması (Blender arka planda):
#   blender.exe --background --python araclar/dogrula.py
# Denetler: her anıt .blend'i ve ana .blend doğru nesnelerle açılır, dokular bu repodaki dokular/'dan yüklenir;
# her glb ve FBX Blender içe aktarıcısıyla yüklenir, dokuları çözülür; glb üçgen sayıları README tablosuyla aynıdır.
# Herhangi bir denetim düşerse çıkış kodu 1.
import os
import re
import sys

import bpy

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOKU = os.path.normcase(os.path.join(KOK, 'dokular'))
ANITLAR = {
    'kul-tigin': ['SM_Orkhon_KulTigin', 'SM_Orkhon_KulTigin_Base'],
    'bilge-kagan': ['SM_Orkhon_BilgeKagan', 'SM_Orkhon_BilgeKagan_Base'],
    'tonyukuk-1': ['SM_Orkhon_Tonyukuk_01'],
    'tonyukuk-2': ['SM_Orkhon_Tonyukuk_02'],
}
UCX = {
    'kul-tigin': ['UCX_SM_Orkhon_KulTigin_00', 'UCX_SM_Orkhon_KulTigin_01', 'UCX_SM_Orkhon_KulTigin_Base_00'],
    'bilge-kagan': ['UCX_SM_Orkhon_BilgeKagan_00', 'UCX_SM_Orkhon_BilgeKagan_01', 'UCX_SM_Orkhon_BilgeKagan_Base_00'],
    'tonyukuk-1': ['UCX_SM_Orkhon_Tonyukuk_01_00'],
    'tonyukuk-2': ['UCX_SM_Orkhon_Tonyukuk_02_00'],
}
hatalar = []


def denet(kosul, mesaj):
    print(('OK   ' if kosul else 'HATA ') + mesaj)
    if not kosul:
        hatalar.append(mesaj)


def gorseller(etiket):
    ims = [im for im in bpy.data.images if im.source == 'FILE']
    denet(len(ims) == 2, f'{etiket}: 2 doku ({sorted(im.name for im in ims)})')
    for im in ims:
        yol = os.path.normcase(os.path.abspath(bpy.path.abspath(im.filepath)))
        _ = len(im.pixels)   # yüklemeyi tetikler
        denet(os.path.dirname(yol) == DOKU and im.has_data and tuple(im.size) == (2048, 2048),
              f'{etiket}: {im.name} <- {im.filepath} yuklu={im.has_data} {tuple(im.size)}')


def ucgen(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


def readme_ucgen():
    metin = open(os.path.join(KOK, 'README.md'), encoding='utf-8').read()
    return {m.group(1): int(m.group(2)) for m in re.finditer(r'^\| `(SM_Orkhon_\w+)` \| (\d+) \|', metin, re.M)}


def bos():
    bpy.ops.wm.read_factory_settings(use_empty=True)


tablo = readme_ucgen()
denet(len(tablo) == 6, f'README üçgen tablosu: {tablo}')

bpy.ops.wm.open_mainfile(filepath=os.path.join(KOK, 'blend', 'orhun-anitlar.blend'))
hepsi = sorted(n for a in ANITLAR for n in ANITLAR[a] + UCX[a])
denet(sorted(o.name for o in bpy.data.objects) == hepsi, f'blend/orhun-anitlar.blend: {len(bpy.data.objects)} nesne')
gorseller('blend/orhun-anitlar.blend')

for a, adlar in ANITLAR.items():
    d = os.path.join(KOK, 'anitlar', a)
    bpy.ops.wm.open_mainfile(filepath=os.path.join(d, a + '.blend'))
    beklenen = sorted(adlar + UCX[a])
    denet(sorted(o.name for o in bpy.data.objects) == beklenen, f'{a}.blend nesneler: {sorted(o.name for o in bpy.data.objects)}')
    denet(all(tuple(o.rotation_euler) == (0, 0, 0) and tuple(o.scale) == (1, 1, 1) for o in bpy.data.objects),
          f'{a}.blend: döndürme/ölçek uygulanmış')
    denet([m.name for m in bpy.data.materials] == ['M_Orkhon_Tas'], f'{a}.blend malzeme: {[m.name for m in bpy.data.materials]}')
    gorseller(f'{a}.blend')

    bos()
    bpy.ops.import_scene.gltf(filepath=os.path.join(d, a + '.glb'))
    meshler = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
    denet(sorted(meshler) == sorted(adlar), f'{a}.glb nesneler: {sorted(meshler)}')
    for n in adlar:
        if n in meshler:
            u = ucgen(meshler[n])
            denet(tablo.get(n) == u, f'{a}.glb {n}: {u} üçgen (README {tablo.get(n)})')
    gorseller(f'{a}.glb')

    bos()
    bpy.ops.import_scene.fbx(filepath=os.path.join(d, a + '.fbx'))
    meshler = sorted(o.name for o in bpy.data.objects if o.type == 'MESH')
    denet(meshler == beklenen, f'{a}.fbx nesneler: {meshler}')
    gorseller(f'{a}.fbx')

print(f'SONUC: {len(hatalar)} hata')
sys.exit(1 if hatalar else 0)
