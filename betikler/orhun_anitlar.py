# Orhun anıtları üreteci: Kül Tigin (+ kaplumbağa kaide), Bilge Kağan (+ kaplumbağa kaide), Tonyukuk I ve II.
# Deterministik: aynı girdi (assets_src/orhun/metin/*.json, assets_src/orhun/font/*) → aynı geometri, aynı doku.
#   "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python tools/blender/orhun_anitlar.py
#   (önizlemesiz hızlı koşu: ... --python tools/blender/orhun_anitlar.py -- --onizleme-yok)
# Çıktılar: assets_src/orhun/{glb,fbx,dokular,onizleme}/, assets_src/blender/orhun-anitlar.blend.
# Ölçüler, yorum kararları ve kaynaklar: assets_src/orhun/README.md. Buradaki sabitleri değiştirip yeniden çalıştır;
# glb/png'leri elle düzenleme.
#
# Eksen: Blender Z yukarı, 1 BU = 1 m; ana yazıtlı yüz Blender -Y'ye bakar (glTF'te +Z, proje kuralı). Taban orijini
# zemin temas noktasında; dikili taş ve kaidesi aynı orijini paylaşır (ikisi aynı noktaya konunca oturur).
# Doku: tek 2048² atlas (renk + normal), her yüzün kendi düzlemsel UV adası. Her dokunun değeri yüzün 3B noktasından
# hesaplanır (ada sınırında dikiş olmaz); yazıt, taç kabartması ve tamga taşın "yan" alanına (alan) çizilip oradan
# örneklenir. Harfler ağ ya da boolean değil: albedoda koyu oyuk + normal haritada oyuk kenarı.
import json
import math
import os
import struct
import sys
import zlib

import bmesh
import bpy
import numpy as np
from mathutils import Vector

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ORHUN = os.path.join(KOK, 'assets_src', 'orhun')
DOKU_DIZIN = os.path.join(ORHUN, 'dokular')
GLB_DIZIN = os.path.join(ORHUN, 'glb')
FBX_DIZIN = os.path.join(ORHUN, 'fbx')
ONIZLEME_DIZIN = os.path.join(ORHUN, 'onizleme')
METIN_DIZIN = os.path.join(ORHUN, 'metin')
FONT_DIZIN = os.path.join(ORHUN, 'font')
BLEND_YOLU = os.path.join(KOK, 'assets_src', 'blender', 'orhun-anitlar.blend')
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ONIZLEME = '--onizleme-yok' not in ARGS

ATLAS = 2048            # atlas kenarı (px); 4096 yapılırsa yazıt okunurluğu ikiye katlanır, dosya 4 kat büyür
PAD = 4                 # ada çevresi taşma payı (px): mip düzeylerinde komşu adanın rengi sızmasın
RENK_PNG = 'orhun_renk.png'
NORMAL_PNG = 'orhun_normal.png'
PURUZ = 0.92            # sabit pürüzlülük: mat taş, parlama yok

# Taş renkleri (sRGB 0-255): ılık gri / soluk bej / kum. Kaynaklar taş türünde çelişiyor (README); renk yorumdur.
TAS = {
    # KT ılık gri, BK belirgin ılık kahve-bej, T1 açık kum-bej, T2 kızılımsı kum (kaynaktaki kumtaşı okuması)
    'KT': (146, 139, 126), 'KT_kaide': (155, 148, 135),
    'BK': (152, 130, 104), 'BK_kaide': (160, 142, 117),
    'T1': (184, 170, 141), 'T2': (168, 139, 108),
}

# Pusula: Blender ekseni → yüz adı. Dikili taşlar doğuya (ana yüz) bakar; Tonyukuk'ta metin batı yüzünde başlar.
YON_STEL = {'-Y': 'dogu', '+Y': 'bati', '+X': 'kuzey', '-X': 'guney'}
YON_TON = {'-Y': 'bati', '+Y': 'dogu', '+X': 'guney', '-X': 'kuzey'}
EKSEN = {'-Y': Vector((0, -1, 0)), '+Y': Vector((0, 1, 0)), '+X': Vector((1, 0, 0)), '-X': Vector((-1, 0, 0))}

# ---------------------------------------------------------------------------------------------------------------
# Anıt ölçüleri (m). Kaynak ve karşılaştırma: README "Ölçüler".
# Taç dış hattı: sağ yarı (x, z) taç tabanından; sol yarı aynalanır, ASIM ile hafif kontrollü bakışımsızlık.
KT_TAC = [(0.625, 0.00), (0.632, 0.12), (0.630, 0.25), (0.612, 0.36), (0.575, 0.45), (0.515, 0.52), (0.44, 0.565),
          (0.35, 0.595), (0.25, 0.61), (0.16, 0.615), (0.10, 0.625), (0.06, 0.645), (0.03, 0.67)]
KT_TAC_TEPE = 0.685
BK_TAC = [(0.59, 0.00), (0.598, 0.12), (0.614, 0.22), (0.605, 0.31), (0.578, 0.41), (0.535, 0.51), (0.47, 0.60),
          (0.39, 0.675), (0.30, 0.73), (0.21, 0.77), (0.13, 0.80), (0.07, 0.83), (0.03, 0.865)]
BK_TAC_TEPE = 0.90

# Ejder kabartması: orta çizgi (taç-yerel x, z), kalınlık kuyruktan başa; derinlik (m). Görünüş koordinatı: ön ve arka
# yüzde aynı çizim (arka yüzde dünya x'i ters).
KT_EJDER = [
    dict(cizgi=[(0.035, 0.575), (0.15, 0.565), (0.27, 0.545), (0.38, 0.505), (0.465, 0.44), (0.505, 0.355),
                (0.49, 0.27), (0.43, 0.215), (0.355, 0.22), (0.30, 0.265), (0.265, 0.325)],
         kalin=(0.034, 0.08, 0.10), derin=0.032),
    dict(cizgi=[(-0.035, 0.585), (-0.15, 0.57), (-0.27, 0.548), (-0.385, 0.507), (-0.468, 0.438), (-0.505, 0.352),
                (-0.488, 0.268), (-0.428, 0.214), (-0.352, 0.222), (-0.298, 0.268), (-0.262, 0.327)],
         kalin=(0.034, 0.08, 0.10), derin=0.036),
]
BK_EJDER = [
    dict(cizgi=[(0.50, 0.10), (0.53, 0.22), (0.51, 0.35), (0.46, 0.47), (0.38, 0.58), (0.28, 0.655), (0.17, 0.705),
                (0.07, 0.735), (-0.03, 0.745), (-0.12, 0.725)],
         kalin=(0.04, 0.072, 0.085), derin=0.028),
    dict(cizgi=[(-0.50, 0.10), (-0.53, 0.22), (-0.51, 0.35), (-0.46, 0.47), (-0.38, 0.575), (-0.27, 0.63),
                (-0.15, 0.655), (-0.03, 0.665), (0.07, 0.675), (0.15, 0.70)],
         kalin=(0.04, 0.072, 0.085), derin=0.044),
]

ANITLAR = [
    dict(kod='KT', ad='SM_Orkhon_KulTigin', dosya='kul-tigin', metin='kul-tigin', tur='stel',
         stel=dict(H=3.35, w0=1.32, w1=1.22, t0=0.46, t1=0.44, pah=0.022, tac=KT_TAC, tac_tepe=KT_TAC_TEPE,
                   tac_w=1.25, tac_t=0.475, ejder=KT_EJDER, kartus=(0.0, 0.08, 0.30, 0.32), tamga='ibex_kt',
                   yazit_alt=0.14, yazit_boy=2.27, asim=(0.004, -0.003, 0.006)),
         kaide=dict(ad='SM_Orkhon_KulTigin_Base', L=2.25, W=1.33, H=0.57, Ls=1.62, n=16, us=3.0,
                    halka=[(0.10, 0.93), (0.17, 1.00), (0.24, 0.995), (0.43, 0.95), (0.52, 0.86)],
                    eyer=(1.24, 0.60, 0.07), bas=dict(boy=0.43, yuk=0.31, gen=0.30, egim=0.05),
                    ayak=dict(x=0.50, y=0.50, acil=0.10, yari=0.125), kuyruk=0.22, kabuk_R=0.25, dilim=24)),
    dict(kod='BK', ad='SM_Orkhon_BilgeKagan', dosya='bilge-kagan', metin='bilge-kagan', tur='stel',
         stel=dict(H=3.60, w0=1.24, w1=1.15, t0=0.50, t1=0.47, pah=0.026, tac=BK_TAC, tac_tepe=BK_TAC_TEPE,
                   tac_w=1.18, tac_t=0.52, ejder=BK_EJDER, kartus=(0.0, 0.17, 0.24, 0.38), tamga='ibex_bk',
                   yazit_alt=0.14, yazit_boy=2.30, asim=(-0.005, 0.004, -0.007)),
         kaide=dict(ad='SM_Orkhon_BilgeKagan_Base', L=2.29, W=1.30, H=0.55, Ls=1.70, n=14, us=2.6,
                    halka=[(0.09, 0.92), (0.15, 1.00), (0.22, 0.99), (0.40, 0.90), (0.50, 0.80)],
                    eyer=(1.18, 0.64, 0.06), bas=dict(boy=0.40, yuk=0.24, gen=0.27, egim=-0.02),
                    ayak=dict(x=0.47, y=0.55, acil=0.14, yari=0.12), kuyruk=0.18, kabuk_R=0.30, dilim=20)),
    dict(kod='T1', ad='SM_Orkhon_Tonyukuk_01', dosya='tonyukuk-1', metin='tonyukuk-1', tur='tas',
         # (z, kalınlık x, genişlik y, merkez x, merkez y): yuvarlak, şişkin ve yukarı daralan tepe
         halka=[(0.00, 0.38, 0.64, 0.0, 0.0), (0.55, 0.372, 0.625, 0.006, 0.010), (1.20, 0.356, 0.585, 0.010, 0.0),
                (1.80, 0.342, 0.535, 0.002, -0.016), (2.12, 0.322, 0.475, -0.006, -0.022),
                (2.31, 0.272, 0.365, -0.004, -0.032), (2.40, 0.172, 0.205, 0.0, -0.036)],
         tepe=2.43, egim=0.0, pah=0.03, siskin=0.008, yazit_alt=0.18, yazit_ust=2.08),
    dict(kod='T2', ad='SM_Orkhon_Tonyukuk_02', dosya='tonyukuk-2', metin='tonyukuk-2', tur='tas',
         # düz kenarlı, köşeli; tepe neredeyse düz ve hafif eğik (y boyunca 2.10 → 2.17)
         halka=[(0.00, 0.29, 0.50, 0.0, 0.0), (0.55, 0.287, 0.493, 0.002, 0.0), (1.10, 0.284, 0.482, 0.003, 0.002),
                (1.62, 0.28, 0.468, 0.0, 0.004), (1.98, 0.276, 0.455, -0.002, 0.004),
                (2.09, 0.262, 0.44, -0.002, 0.004)],
         tepe=2.135, egim=0.07, pah=0.02, siskin=0.003, yazit_alt=0.16, yazit_ust=1.93),
]

# Atlas yoğunluk ağırlıkları (px/m = k × ağırlık; k atlası dolduracak en büyük değer, ikili arama)
AGIRLIK = {('KT', 'dogu'): 1.25, ('KT', 'bati'): 0.62, ('BK', 'bati'): 0.80, 'yazit': 0.95,
           'tac': 0.5, 'ejder': 0.5, 'bas': 0.3, 'ayak': 0.2, 'genel': 0.16}


# ---------------------------------------------------------------------------------------------------------------
# Geometri
def newell(pts):
    n = Vector((0.0, 0.0, 0.0))
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n


class Govde:
    """Bir nesnenin yüz listesi: her yüz nokta listesi + parça adı (+ yazıt yüzü adı). Sarım dışa bakacak biçimde."""

    def __init__(self, ad, kod, yonler):
        self.ad, self.kod, self.yonler, self.yuzler = ad, kod, yonler, []
        self.parca_nokta = {}

    def yuz(self, pts, disari, parca):
        pts = [Vector(p) for p in pts]
        temiz = [p for i, p in enumerate(pts) if (p - pts[i - 1]).length > 1e-7]
        if len(temiz) < 3:
            return
        n = newell(temiz)
        if n.length < 1e-10:
            return
        if n.dot(Vector(disari)) < 0:
            temiz.reverse()
            n = -n
        n.normalize()
        yon = None
        if parca in ('govde', 'tac', 'ejder'):
            for e, ad in self.yonler.items():
                if n.dot(EKSEN[e]) > 0.9:
                    yon = ad
        self.yuzler.append(dict(p=temiz, n=n, parca=parca, yon=yon))
        self.parca_nokta.setdefault(parca, []).extend(temiz)


def merkez(pts):
    return sum(pts, Vector()) / len(pts)


def loft(g, halkalar, parca, kapak_alt=None, kapak_ust=None):
    for A, B in zip(halkalar, halkalar[1:]):
        c = (merkez(A) + merkez(B)) / 2
        for j in range(len(A)):
            k = (j + 1) % len(A)
            q = [A[j], A[k], B[k], B[j]]
            g.yuz(q, merkez(q) - c, parca)
    if kapak_alt:
        g.yuz(halkalar[0], kapak_alt, parca)
    if kapak_ust:
        g.yuz(halkalar[-1], kapak_ust, parca)


def ic_ofset(poli, d):
    """Saat yönü tersine (CCW) 2B çokgeni d kadar içeri kaydırır (köşede gönye)."""
    out = []
    n = len(poli)
    for i in range(n):
        p0, p1, p2 = Vector(poli[i - 1]), Vector(poli[i]), Vector(poli[(i + 1) % n])
        d1 = (p1 - p0).normalized()
        d2 = (p2 - p1).normalized()
        n1 = Vector((-d1.y, d1.x))
        n2 = Vector((-d2.y, d2.x))
        m = n1 + n2
        m = m / max(1.0 + n1.dot(n2), 0.3)
        out.append(p1 + m * d)
    return out


def serit(cizgi, kalin):
    """Orta çizgi + kalınlık (kuyruk, gövde, baş) → basit çokgen (kuyruk ucu ve baş ucu sivri)."""
    P = [Vector(p) for p in cizgi]
    n = len(P)
    sol, sag = [], []
    for i in range(n):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        nn = Vector((-t.y, t.x))
        f = i / (n - 1)
        w = kalin[0] + (kalin[1] - kalin[0]) * min(1.0, f * 2.5) if f < 0.75 else kalin[1] + (kalin[2] - kalin[1]) * (f - 0.75) / 0.25
        sol.append(P[i] + nn * w / 2)
        sag.append(P[i] - nn * w / 2)
    t0 = (P[0] - P[1]).normalized()
    t1 = (P[-1] - P[-2]).normalized()
    kuyruk = P[0] + t0 * kalin[0] * 0.9
    bas = P[-1] + t1 * kalin[2] * 0.75
    poli = [kuyruk] + sag + [bas] + list(reversed(sol))
    # CCW'ye çevir
    alan = sum(a.x * b.y - b.x * a.y for a, b in zip(poli, poli[1:] + poli[:1]))
    return poli if alan > 0 else list(reversed(poli))


def stel_yap(a):
    s = a['stel']
    k = a['kaide']
    g = Govde(a['ad'], a['kod'], YON_STEL)
    z0 = k['H']                                  # görünen taban: kaplumbağa eyerinin üstü
    tac_h = s['tac_tepe']
    zc = z0 + s['H'] - tac_h                     # gövde üstü = taç tabanı
    c = s['pah']
    ax, ax2, ax3 = s['asim']

    def kesit(z, cx, w, t, sag_ek=0.0):
        hw, ht = w / 2, t / 2
        pts = [(hw + sag_ek, -ht + c), (hw + sag_ek, ht - c), (hw + sag_ek - c, ht), (-hw + c, ht), (-hw, ht - c),
               (-hw, -ht + c), (-hw + c, -ht), (hw + sag_ek - c, -ht)]
        return [Vector((cx + x, y, z)) for x, y in pts]

    zm = (z0 + zc) / 2
    wm = (s['w0'] + s['w1']) / 2
    tm = (s['t0'] + s['t1']) / 2
    halkalar = [kesit(z0, 0.0, s['w0'], s['t0']), kesit(zm, ax, wm, tm), kesit(zc, ax2, s['w1'], s['t1'], -ax3)]
    loft(g, halkalar, 'govde', kapak_alt=(0, 0, -1))
    # zıvana: eyerdeki yuvaya giren alt dil (görünmez; taş tek başına konursa da yere oturmuş görünür)
    zx, zy, zd = 0.45, 0.15, 0.07
    alt = [Vector((x, y, z0 - zd)) for x, y in ((zx, -zy), (zx, zy), (-zx, zy), (-zx, -zy))]
    ust = [Vector((x, y, z0)) for x, y in ((zx, -zy), (zx, zy), (-zx, zy), (-zx, -zy))]
    loft(g, [alt, ust], 'zivana', kapak_alt=(0, 0, -1))

    # Taç: dış hat çokgeni (x, z), ön ve arka düzlemi, pah halkası
    sag = s['tac']
    sol = [(-x, z * (1.0 - 0.012 * (z / tac_h) ** 2)) for x, z in sag]   # sol omuz ~1 cm alçak
    hat = [sag[0]] + sag[1:] + [(0.0, tac_h)] + list(reversed(sol[1:])) + [sol[0]]
    # CCW (x sağ, z yukarı): sol alt → sağ alt → sağ kenar yukarı → tepe → sol kenar aşağı
    hat = [sol[0]] + hat[:-1]
    hat = [Vector((x * s['tac_w'] / (2 * sag[0][0]), z)) for x, z in hat]
    ic = ic_ofset([tuple(p) for p in hat], c)
    yon_ = s['tac_t'] / 2

    def p3(v2, y):
        return Vector((v2.x + ax2, y, zc + v2.y))

    on_y, arka_y = -yon_, yon_
    g.yuz([p3(p, on_y) for p in ic], (0, -1, 0), 'tac')
    g.yuz([p3(p, arka_y) for p in ic], (0, 1, 0), 'tac')
    n = len(hat)
    for i in range(n):
        j = (i + 1) % n
        e = hat[j] - hat[i]
        dis = Vector((e.y, 0, -e.x)).normalized()       # CCW hattın dış normali (x, z)
        g.yuz([p3(ic[i], on_y), p3(ic[j], on_y), p3(hat[j], on_y + c), p3(hat[i], on_y + c)], dis + Vector((0, -1, 0)), 'tac_kenar')
        g.yuz([p3(hat[i], on_y + c), p3(hat[j], on_y + c), p3(hat[j], arka_y - c), p3(hat[i], arka_y - c)], dis, 'tac_kenar')
        g.yuz([p3(hat[i], arka_y - c), p3(hat[j], arka_y - c), p3(ic[j], arka_y), p3(ic[i], arka_y)], dis + Vector((0, 1, 0)), 'tac_kenar')

    # Ejder çifti: her geniş yüzde bir çift alçak kabartma (ön: x olduğu gibi, arka: görünüşte aynı → dünya x ters)
    ejder_poli = []
    for e in s['ejder']:
        poli = serit(e['cizgi'], e['kalin'])
        ejder_poli.append((poli, e))
        for yuz_y, isaret, ayna in ((on_y, -1, 1), (arka_y, 1, -1)):
            ust_ = [Vector((ayna * p.x + ax2, yuz_y + isaret * e['derin'], zc + p.y)) for p in poli]
            tab = [Vector((ayna * p.x + ax2, yuz_y + isaret * 0.002, zc + p.y)) for p in poli]
            g.yuz(ust_, (0, isaret, 0), 'ejder')
            m = merkez(ust_)
            for i in range(len(poli)):
                j = (i + 1) % len(poli)
                q = [tab[i], tab[j], ust_[j], ust_[i]]
                d = merkez(q) - m
                d.y = 0
                g.yuz(q, d, 'ejder_yan')
    g.stel = dict(z0=z0, zc=zc, tac_h=tac_h, ax2=ax2, hat=hat, ejder=ejder_poli, on_y=on_y, arka_y=arka_y)
    return g


def kaplumbaga_yap(a):
    k = a['kaide']
    g = Govde(k['ad'], a['kod'] + '_kaide', {})
    n, e = k['n'], k['us']
    A, B = k['W'] / 2, k['Ls'] / 2

    def plan(s, z, ofs=0.0):
        pts = []
        for i in range(n):
            t = 2 * math.pi * (i + 0.5) / n + ofs
            c_, s_ = math.cos(t), math.sin(t)
            x = A * s * math.copysign(abs(c_) ** (2 / e), c_)
            y = B * s * math.copysign(abs(s_) ** (2 / e), s_)
            pts.append(Vector((x, y, z)))
        return pts

    halkalar = [plan(s, z) for z, s in k['halka']]
    loft(g, halkalar, 'kabuk', kapak_alt=(0, 0, -1), kapak_ust=(0, 0, 1))
    g.kabuk = dict(A=A, B=B, halka=k['halka'])
    # Eyer ve yuva (stelin zıvanası buraya oturur)
    ew, ed, eh = k['eyer']
    H = k['H']
    zt, za = H, H - eh
    o = [(ew / 2, -ed / 2), (ew / 2, ed / 2), (-ew / 2, ed / 2), (-ew / 2, -ed / 2)]
    h = [(0.46, -0.16), (0.46, 0.16), (-0.46, 0.16), (-0.46, -0.16)]
    O = lambda z: [Vector((x, y, z)) for x, y in o]
    Hh = lambda z: [Vector((x, y, z)) for x, y in h]
    loft(g, [O(za), O(zt)], 'eyer', kapak_alt=(0, 0, -1))
    ot, ht_, hb = O(zt), Hh(zt), Hh(zt - 0.07)
    for i in range(4):
        j = (i + 1) % 4
        g.yuz([ot[i], ot[j], ht_[j], ht_[i]], (0, 0, 1), 'eyer')
        q = [ht_[i], ht_[j], hb[j], hb[i]]
        g.yuz(q, -merkez(q) * Vector((1, 1, 0)), 'eyer')
    g.yuz(hb, (0, 0, 1), 'eyer')

    # Baş: boyun kabuktan öne (+Y, batı) uzanır; özgün baş kayıp, bütün olarak modellenir (README)
    b = k['bas']
    y0 = B - 0.17
    kes = [(y0, 0.34, 0.25, 0.25), (B + 0.05, b['gen'] - 0.02, 0.19, b['yuk'] - 0.02),
           (B + b['boy'] * 0.62, b['gen'], 0.21, b['yuk'] + b['egim']), (B + b['boy'], b['gen'] * 0.52, 0.12, b['yuk'] + b['egim'] - 0.02)]
    bas_h = []
    for y, w, hh, zc in kes:
        bas_h.append([Vector((w / 2 * math.cos(2 * math.pi * i / 8 + math.pi / 8), y, zc + hh / 2 * math.sin(2 * math.pi * i / 8 + math.pi / 8))) for i in range(8)])
    loft(g, bas_h, 'bas', kapak_ust=(0, 1, 0))
    g.bas = dict(y_goz=B + b['boy'] * 0.70, z_goz=kes[2][3] + 0.035, x_goz=b['gen'] * 0.42, y_burun=B + b['boy'],
                 z_burun=kes[3][3], z_agiz=kes[3][3] - 0.015)
    # Ayaklar: kabuğun altından dışa ve aşağı açılır; ön ayaklar öne, arka ayaklar geriye
    ay = k['ayak']
    g.ayak = []
    for sx in (1, -1):
        for sy in (1, -1):
            r = ay['yari']
            ust_m = Vector((sx * ay['x'], sy * ay['y'], 0.15))
            diz_m = Vector((sx * (ay['x'] + ay['acil'] * 0.8), sy * (ay['y'] + 0.06), 0.075))
            tab_m = Vector((sx * (ay['x'] + ay['acil']), sy * (ay['y'] + 0.10), 0.0))
            yon = math.atan2(sy * 0.6, sx * 1.0)
            hl = []
            for m, rr, uz in ((tab_m, r * 1.08, 1.25), (diz_m, r * 0.92, 1.05), (ust_m, r, 1.0)):
                hl.append([Vector((m.x + rr * uz * math.cos(2 * math.pi * i / 6) * math.cos(yon) - rr * math.sin(2 * math.pi * i / 6) * math.sin(yon),
                                   m.y + rr * uz * math.cos(2 * math.pi * i / 6) * math.sin(yon) + rr * math.sin(2 * math.pi * i / 6) * math.cos(yon),
                                   m.z)) for i in range(6)])
            loft(g, hl, 'ayak', kapak_alt=(0, 0, -1))
            g.ayak.append(dict(m=tab_m, yon=yon))
    # Kuyruk: arkaya (-Y), kısa, sivri
    kl = k['kuyruk']
    kh = [[Vector((0.07 * math.cos(2 * math.pi * i / 5), -B + 0.08, 0.17 + 0.05 * math.sin(2 * math.pi * i / 5))) for i in range(5)],
          [Vector((0.045 * math.cos(2 * math.pi * i / 5), -B - kl * 0.5, 0.12 + 0.03 * math.sin(2 * math.pi * i / 5))) for i in range(5)]]
    loft(g, kh, 'kuyruk')
    uc = Vector((0.0, -B - kl, 0.07))
    for i in range(5):
        j = (i + 1) % 5
        tri = [kh[1][i], kh[1][j], uc]
        g.yuz(tri, merkez(tri) - Vector((0, -B - kl * 0.5, 0.12)), 'kuyruk')
    return g


def kesit_ara(halka, z):
    """Halka listesinde z yüksekliğindeki kesit (doğrusal ara değer)."""
    for h0, h1 in zip(halka, halka[1:]):
        if h0[0] <= z <= h1[0]:
            f = (z - h0[0]) / (h1[0] - h0[0])
            return tuple(a + (b - a) * f for a, b in zip(h0, h1))
    return halka[-1]


def tas_yap(a):
    g = Govde(a['ad'], a['kod'], YON_TON)
    c, e = a['pah'], a['siskin']

    def kesit(z, t, w, cx, cy):
        ht, hw = t / 2, w / 2
        pts = [(ht, -hw + c), (ht + e, 0.0), (ht, hw - c), (ht - c, hw), (-ht + c, hw), (-ht, hw - c), (-ht - e, 0.0),
               (-ht, -hw + c), (-ht + c, -hw), (ht - c, -hw)]
        return [Vector((cx + x, cy + y, z)) for x, y in pts]

    halkalar = [kesit(*h) for h in a['halka']]
    if a['egim'] > 0:
        # T2: düz, hafif eğik tepe
        son = a['halka'][-1]
        tepe = [Vector((p.x, p.y, a['tepe'] - 0.035 + a['egim'] * (p.y - son[4] + son[2] / 2) / son[2])) for p in kesit(son[0], son[1] - 0.03, son[2] - 0.03, son[3], son[4])]
        halkalar.append(tepe)
        loft(g, halkalar, 'govde', kapak_alt=(0, 0, -1), kapak_ust=(0, 0, 1))
    else:
        # T1: yuvarlak tepe → yelpaze
        loft(g, halkalar, 'govde', kapak_alt=(0, 0, -1))
        son = halkalar[-1]
        m = merkez(son)
        uc = Vector((m.x, m.y, a['tepe']))
        for i in range(len(son)):
            j = (i + 1) % len(son)
            tri = [son[i], son[j], uc]
            g.yuz(tri, merkez(tri) - (m - Vector((0, 0, 0.3))), 'govde_tepe')
    return g


# ---------------------------------------------------------------------------------------------------------------
# Yüz çerçevesi ve atlas yerleşimi
def cerceve(f):
    n = f['n']
    U = Vector((0, 0, 1)).cross(n)
    if U.length < 0.3:
        U = Vector((1, 0, 0))
    U.normalize()
    V = n.cross(U).normalized()
    O = f['p'][0]
    uv = [((p - O).dot(U), (p - O).dot(V)) for p in f['p']]
    us = [q[0] for q in uv]
    vs = [q[1] for q in uv]
    f.update(O=O, U=U, V=V, umin=min(us), umax=max(us), vmin=min(vs), vmax=max(vs), uvm=uv)


def agirlik(kod, f):
    if f['parca'] == 'govde' and f['yon']:
        return AGIRLIK.get((kod, f['yon']), AGIRLIK['yazit'])
    return AGIRLIK.get(f['parca'], AGIRLIK['genel'])


def skyline_yerlestir(kutular, S):
    """Basit gökyüzü-çizgisi (skyline) yerleştirici: her kutu için en alçak üst kenarı veren x. Deterministik."""
    sky = [(0, 0, S)]   # (x, y, genişlik)
    yer = {}
    for kid, w, h in kutular:
        en_iyi = None
        for i in range(len(sky)):
            x = sky[i][0]
            if x + w > S:
                break
            y, kalan, j = 0, w, i
            while kalan > 0:
                y = max(y, sky[j][1])
                kalan -= sky[j][2]
                j += 1
            if y + h <= S and (en_iyi is None or (y + h, x) < (en_iyi[0], en_iyi[1])):
                en_iyi = (y + h, x, y, i)
        if en_iyi is None:
            return None
        _, x, y, i = en_iyi
        yer[kid] = (x, y)
        yeni = (x, y + h, w)
        # skyline'ı güncelle
        sonraki = []
        for sx, sy, sw in sky:
            bas, son = sx, sx + sw
            if son <= x or bas >= x + w:
                sonraki.append((sx, sy, sw))
            else:
                if bas < x:
                    sonraki.append((bas, sy, x - bas))
                if son > x + w:
                    sonraki.append((x + w, sy, son - (x + w)))
        sonraki.append(yeni)
        sonraki.sort()
        birlesik = []
        for seg in sonraki:
            if birlesik and birlesik[-1][1] == seg[1] and birlesik[-1][0] + birlesik[-1][2] == seg[0]:
                birlesik[-1] = (birlesik[-1][0], seg[1], birlesik[-1][2] + seg[2])
            else:
                birlesik.append(seg)
        sky = birlesik
    return yer


def atlas_yerlestir(govdeler):
    yuzler = []
    for g in govdeler:
        for i, f in enumerate(g.yuzler):
            cerceve(f)
            f['w8'] = agirlik(g.kod.split('_')[0], f) if g.kod.endswith('_kaide') is False else AGIRLIK.get(f['parca'], AGIRLIK['genel'])
            yuzler.append((g, i, f))

    def dene(k):
        kutular = []
        for idx, (g, i, f) in enumerate(yuzler):
            d = k * f['w8']
            w = max(2, math.ceil((f['umax'] - f['umin']) * d)) + 2 * PAD
            h = max(2, math.ceil((f['vmax'] - f['vmin']) * d)) + 2 * PAD
            kutular.append((idx, w, h))
        kutular.sort(key=lambda q: (-q[2], -q[1], q[0]))
        return skyline_yerlestir(kutular, ATLAS), kutular

    alt, ust = 20.0, 2000.0
    en_iyi = None
    for _ in range(18):
        k = (alt + ust) / 2
        yer, kutular = dene(k)
        if yer is None:
            ust = k
        else:
            alt = k
            en_iyi = (k, yer, kutular)
    k, yer, kutular = en_iyi
    k = round(k, 3)
    yer, kutular = dene(k)
    boyut = {idx: (w, h) for idx, w, h in kutular}
    for idx, (g, i, f) in enumerate(yuzler):
        x, y = yer[idx]
        w, h = boyut[idx]
        f.update(d=k * f['w8'], rx=x, ry=y, rw=w, rh=h)
    return k


# ---------------------------------------------------------------------------------------------------------------
# Gürültü (deterministik, tohumlu karma; rastgele üreteç yok)
def karma(ix, iy, iz, tohum):
    h = (ix.astype(np.uint64) * np.uint64(73856093)) ^ (iy.astype(np.uint64) * np.uint64(19349663)) \
        ^ (iz.astype(np.uint64) * np.uint64(83492791)) ^ np.uint64(tohum * 2654435761 & 0xFFFFFFFF)
    h = h & np.uint64(0xFFFFFFFF)
    h = (h ^ (h >> np.uint64(13))) * np.uint64(1274126177) & np.uint64(0xFFFFFFFF)
    h = h ^ (h >> np.uint64(16))
    return h.astype(np.float64) / 4294967296.0


def deger_gurultu(P, frek, tohum):
    p = P * frek
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    toplam = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                toplam = toplam + w * karma(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, tohum)
    return toplam


def fbm(P, frekler, tohum):
    t, ag = 0.0, 0.0
    for j, (fr, a) in enumerate(frekler):
        t = t + a * deger_gurultu(P, fr, tohum + j * 17)
        ag += a
    return t / ag


# ---------------------------------------------------------------------------------------------------------------
# Font glifleri: Blender metin nesnesi → üçgenler (font birimi) → piksel ızgarasına örtü (coverage)
class Glifler:
    def __init__(self, yol):
        self.font = bpy.data.fonts.load(yol)
        self.cu = bpy.data.curves.new('glif', 'FONT')
        self.cu.font = self.font
        self.ob = bpy.data.objects.new('glif', self.cu)
        bpy.context.scene.collection.objects.link(self.ob)
        self.tri = {}

    def ucgenler(self, ch):
        if ch not in self.tri:
            self.cu.body = ch
            dg = bpy.context.evaluated_depsgraph_get()
            e = self.ob.evaluated_get(dg)
            m = e.to_mesh()
            m.calc_loop_triangles()
            co = np.array([(v.co.x, v.co.y) for v in m.vertices], dtype=np.float64).reshape(-1, 2)
            idx = np.array([t.vertices[:] for t in m.loop_triangles], dtype=np.int64).reshape(-1, 3)
            self.tri[ch] = co[idx] if len(idx) else np.zeros((0, 3, 2))
            e.to_mesh_clear()
        return self.tri[ch]

    def sil(self):
        bpy.data.objects.remove(self.ob)
        bpy.data.curves.remove(self.cu)


def ucgen_rasterla(tris, w, h, ss=3):
    """tris (T,3,2) piksel koordinatında (x sağa, y yukarı = satır) → (h, w) örtü [0,1]."""
    acc = np.zeros((h * ss, w * ss), dtype=bool)
    T = tris * ss
    for t in T:
        x0 = max(int(math.floor(t[:, 0].min())), 0)
        x1 = min(int(math.ceil(t[:, 0].max())), w * ss)
        y0 = max(int(math.floor(t[:, 1].min())), 0)
        y1 = min(int(math.ceil(t[:, 1].max())), h * ss)
        if x1 <= x0 or y1 <= y0:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        (ax_, ay_), (bx, by), (cx, cy) = t
        e0 = (bx - ax_) * (Y - ay_) - (by - ay_) * (X - ax_)
        e1 = (cx - bx) * (Y - by) - (cy - by) * (X - bx)
        e2 = (ax_ - cx) * (Y - cy) - (ay_ - cy) * (X - cx)
        ic = ((e0 >= 0) & (e1 >= 0) & (e2 >= 0)) | ((e0 <= 0) & (e1 <= 0) & (e2 <= 0))
        acc[y0:y1, x0:x1] |= ic
    return acc.reshape(h, ss, w, ss).mean(axis=(1, 3))


def kapsul_mesafe(X, Y, cizgi):
    d = np.full(X.shape, 1e9)
    for (ax_, ay_), (bx, by) in zip(cizgi, cizgi[1:]):
        px, py = X - ax_, Y - ay_
        ex, ey = bx - ax_, by - ay_
        hh = np.clip((px * ex + py * ey) / max(ex * ex + ey * ey, 1e-12), 0, 1)
        d = np.minimum(d, np.hypot(px - ex * hh, py - ey * hh))
    return d


def poligon_ic(X, Y, poli):
    ic = np.zeros(X.shape, dtype=bool)
    n = len(poli)
    for i in range(n):
        x1, y1 = poli[i]
        x2, y2 = poli[(i + 1) % n]
        if y1 == y2:
            continue
        kes = ((y1 > Y) != (y2 > Y)) & (X < (x2 - x1) * (Y - y1) / (y2 - y1) + x1)
        ic ^= kes
    return ic


# ---------------------------------------------------------------------------------------------------------------
# Yan alanı: bir taş yüzünün (u yatay, v = dünya z) yükseklik (m, oyuk < 0) ve koyuluk haritası
class Alan:
    def __init__(self, U, umin, umax, vmin, vmax, cozunurluk):
        self.U, self.umin, self.vmin, self.r = U, umin, vmin, cozunurluk
        self.w = int(math.ceil((umax - umin) * cozunurluk))
        self.h = int(math.ceil((vmax - vmin) * cozunurluk))
        self.H = np.zeros((self.h, self.w), np.float32)
        self.K = np.zeros((self.h, self.w), np.float32)

    def izgara(self, u0, u1, v0, v1):
        """Alt dikdörtgenin piksel dilimi ve merkez koordinatları."""
        x0 = max(int(math.floor((u0 - self.umin) * self.r)), 0)
        x1 = min(int(math.ceil((u1 - self.umin) * self.r)), self.w)
        y0 = max(int(math.floor((v0 - self.vmin) * self.r)), 0)
        y1 = min(int(math.ceil((v1 - self.vmin) * self.r)), self.h)
        if x1 <= x0 or y1 <= y0:
            return None
        X, Y = np.meshgrid(self.umin + (np.arange(x0, x1) + 0.5) / self.r, self.vmin + (np.arange(y0, y1) + 0.5) / self.r)
        return (slice(y0, y1), slice(x0, x1)), X, Y

    def oy(self, dil, ort, derin, koyu):
        """Oyma: örtü ort [0,1] → yükseklik -derin·ort (en derin kalır), koyuluk."""
        self.H[dil] = np.minimum(self.H[dil], -derin * ort)
        self.K[dil] = np.maximum(self.K[dil], koyu * ort)

    def kabart(self, dil, ort, yuk):
        self.H[dil] = np.maximum(self.H[dil], yuk * ort)

    def damga(self, bitmap, u0, v0, derin, koyu):
        x0 = int(round((u0 - self.umin) * self.r))
        y0 = int(round((v0 - self.vmin) * self.r))
        h, w = bitmap.shape
        bx0, by0 = max(0, -x0), max(0, -y0)
        x1, y1 = min(self.w, x0 + w), min(self.h, y0 + h)
        if x1 <= max(x0, 0) or y1 <= max(y0, 0):
            return
        b = bitmap[by0:by0 + (y1 - max(y0, 0)), bx0:bx0 + (x1 - max(x0, 0))]
        self.oy((slice(max(y0, 0), y1), slice(max(x0, 0), x1)), b, derin, koyu)

    def ornekle(self, u, v, olcek=1.0):
        """Çift doğrusal örnekleme; olcek>1 ise 4 dokunuşlu kutu süzgeci (alan atlastan ince ise kenar tırtığı olmasın)."""
        def bir(uu, vv):
            fx = (uu - self.umin) * self.r - 0.5
            fy = (vv - self.vmin) * self.r - 0.5
            x0 = np.floor(fx).astype(np.int64)
            y0 = np.floor(fy).astype(np.int64)
            tx, ty = fx - x0, fy - y0
            x0c, x1c = np.clip(x0, 0, self.w - 1), np.clip(x0 + 1, 0, self.w - 1)
            y0c, y1c = np.clip(y0, 0, self.h - 1), np.clip(y0 + 1, 0, self.h - 1)
            out = []
            for A in (self.H, self.K):
                a = A[y0c, x0c] * (1 - tx) + A[y0c, x1c] * tx
                b = A[y1c, x0c] * (1 - tx) + A[y1c, x1c] * tx
                out.append(a * (1 - ty) + b * ty)
            return out
        if olcek <= 1.3:
            return bir(u, v)
        o = 0.25 * olcek / self.r
        H = K = 0
        for du, dv in ((-o, -o), (o, -o), (-o, o), (o, o)):
            h_, k_ = bir(u + du, v + dv)
            H, K = H + h_ / 4, K + k_ / 4
        return H, K


# Tamga çizimleri (birim kutu, (x, y) y yukarı). Ölçülmüş çizim yok: README'deki yayımlanmış stilizasyonlardan.
TAMGA = {
    # Ölçülmüş çizim yok. İkisi de Aşina tipi profilden dağ keçisi (araştırma notu §3.3: "güvenli model profilden
    # dağ keçisi, boynuz geriye, kısa kuyruk, dört bacak"); stilizasyon commons "Ashina_Tribe_Tamga.svg" (CC0)
    # betimindeki dağ keçisi düzeni (baş sol üstte, orak boynuz gövde üstüne geriye) temel alınarak çizildi.
    # KT: uzun gövde, ayakta duran, boynuz gövdenin ortasına kadar uzanan geniş orak.
    'ibex_kt': dict(oran=1.6, cizgiler=[
        ([(0.45, 0.50), (1.20, 0.48)], 0.24),                                     # gövde
        ([(0.45, 0.52), (0.32, 0.70)], 0.12),                                     # boyun
        ([(0.32, 0.70), (0.16, 0.62)], 0.10),                                     # baş (burun aşağı)
        ([(0.34, 0.78), (0.40, 0.92), (0.58, 0.98), (0.78, 0.92), (0.88, 0.78)], 0.07),   # orak boynuz
        ([(0.52, 0.42), (0.48, 0.06)], 0.065), ([(0.66, 0.42), (0.68, 0.06)], 0.065),     # ön bacaklar
        ([(1.06, 0.42), (1.02, 0.06)], 0.065), ([(1.18, 0.42), (1.24, 0.06)], 0.065),     # arka bacaklar
        ([(1.28, 0.54), (1.40, 0.66)], 0.06)]),                                   # kuyruk
    # BK: kısa, toplu gövde, sıçrayan (ön bacaklar öne, arkalar geriye), daha yüksek yarım daire boynuz.
    'ibex_bk': dict(oran=1.35, cizgiler=[
        ([(0.40, 0.42), (0.98, 0.46)], 0.22),
        ([(0.40, 0.46), (0.30, 0.64)], 0.11),
        ([(0.30, 0.64), (0.14, 0.58)], 0.10),
        ([(0.30, 0.72), (0.32, 0.90), (0.48, 1.00), (0.70, 0.98), (0.86, 0.86), (0.92, 0.72)], 0.07),
        ([(0.44, 0.36), (0.26, 0.04)], 0.065), ([(0.56, 0.36), (0.40, 0.04)], 0.065),
        ([(0.88, 0.38), (1.06, 0.06)], 0.065), ([(0.98, 0.40), (1.18, 0.08)], 0.065),
        ([(1.06, 0.50), (1.16, 0.62)], 0.06)]),
}


class YaziDizgici:
    """Runik ve Çince sütunları alana basar. Runik: satır yukarıdan aşağı, glif saat yönü tersine 90° döner (tepesi
    sola bakar), sütunlar KT/BK'de sağdan sola, Tonyukuk'ta soldan sağa (README "Yorumlar")."""

    def __init__(self, turk, cin):
        self.turk, self.cin = turk, cin
        self.bitmap = {}
        # Eski Türk glifleri: büyük harf yüksekliği 1 birim olacak ölçek
        self.turk_h = None

    def runik_olcu(self, ch):
        t = self.turk.ucgenler(ch)
        if len(t) == 0:
            return t, 0.0, 0.5
        xmin = t[..., 0].min()
        return t, xmin, (t[..., 0].max() - xmin)

    def turk_yukseklik(self, metinler):
        ys = [self.turk.ucgenler(ch)[..., 1].max() for m in metinler for ch in m if 0x10C00 <= ord(ch) <= 0x10C4F]
        self.turk_h = max(ys)

    def jetonlar(self, metin, tonyukuk):
        out = []
        for ch in metin:
            o = ord(ch)
            if 0x10C00 <= o <= 0x10C4F:
                if tonyukuk and o == 0x10C1D:
                    ch = '\U00010C1C'     # not 4.1: Yenisei ÖK, Orhon fontunda ÖK'e normalleştirilir
                t, xmin, bw = self.runik_olcu(ch)
                out.append(('g', ch, bw / self.turk_h + 0.16))
            elif ch == ':':
                out.append(('ayrac', None, 0.42))
            elif ch == '·':
                out.append(('silik', None, 0.75))
            elif ch == '…':
                out.append(('silik', None, 2.2))
            else:
                out.append(('bosluk', None, 0.3))
        return out

    def runik_bitmap(self, ch, s, r):
        anahtar = (ch, s, r)
        if anahtar not in self.bitmap:
            t, xmin, bw = self.runik_olcu(ch)
            k = s / self.turk_h * r            # font birimi → alan pikseli
            w = int(math.ceil(s * r)) + 2
            h = int(math.ceil(bw * k)) + 2
            # (gx, gy) → yerel (lx, ly): lx = (H - gy)·k (tepe sola), ly = (gx - xmin)·k (satır başı yukarı)
            T = np.empty_like(t)
            T[..., 0] = (self.turk_h - t[..., 1]) * k + 1
            T[..., 1] = (t[..., 0] - xmin) * k + 1
            self.bitmap[anahtar] = ucgen_rasterla(T, w, h)
        return self.bitmap[anahtar]

    def silik_bant(self, alan, u0, u1, v0, v1, tohum, derin=0.0009):
        """Okunmaz silik sütun: sığ, düzensiz aşınmış oluk (harf şekli yok)."""
        iz = alan.izgara(u0, u1, v0, v1)
        if iz is None:
            return
        dil, X, Y = iz
        cu, cw = (u0 + u1) / 2, (u1 - u0) / 2
        kenar = np.clip(1.2 - np.abs(X - cu) / cw, 0, 1)
        P = np.stack([X * 3.1, Y, np.full(X.shape, tohum * 0.37)], -1)
        n = fbm(P, ((22.0, 1.0), (70.0, 0.6)), tohum)
        ort = np.clip(kenar * (0.55 + 0.9 * (n - 0.5)), 0, 1)
        alan.oy(dil, ort, derin, 0.20)

    def runik_sutun(self, alan, uc, cw, v_ust, v_alt, metin, s_tavan, tonyukuk, tohum, derin=0.0045):
        jet = self.jetonlar(metin, tonyukuk)
        if not jet:
            self.silik_bant(alan, uc - 0.36 * cw, uc + 0.36 * cw, v_alt, v_ust, tohum)
            return None
        toplam = sum(j[2] for j in jet)
        L = v_ust - v_alt
        s = min(L / toplam, s_tavan, 0.74 * cw)
        s = round(s * 4000) / 4000          # 0.25 mm adım: bitmap önbelleği
        v = v_ust
        for tur, ch, ad in jet:
            yuk = ad * s
            if tur == 'g':
                bm = self.runik_bitmap(ch, s, alan.r)
                alan.damga(bm, uc - s / 2 - 1 / alan.r, v - yuk + 0.16 * s / 2 - 1 / alan.r, derin, 0.85)
            elif tur == 'ayrac':
                iz = alan.izgara(uc - s / 2, uc + s / 2, v - yuk, v)
                if iz:
                    dil, X, Y = iz
                    vm = v - yuk / 2
                    d = np.minimum(np.hypot(X - (uc - 0.2 * s), Y - vm), np.hypot(X - (uc + 0.2 * s), Y - vm))
                    alan.oy(dil, np.clip((0.1 * s - d) * alan.r + 0.5, 0, 1), derin * 0.8, 0.6)
            elif tur == 'silik':
                self.silik_bant(alan, uc - 0.42 * s, uc + 0.42 * s, v - yuk, v, tohum + int(v * 1000), derin=0.0016)
            v -= yuk
        if v - v_alt > 0.05:
            self.silik_bant(alan, uc - 0.36 * cw, uc + 0.36 * cw, v_alt, v, tohum + 7)
        return s

    def cince_sutun(self, alan, uc, c, v_ust, karakterler, tohum, derin=0.005):
        v = v_ust
        # CJK em kutusu: kullanılan tüm karakterlerin ortak sınır kutusu
        for ch in karakterler:
            if ch == '□':
                self.silik_bant(alan, uc - 0.42 * c, uc + 0.42 * c, v - c, v, tohum + int(v * 1000), derin=0.0018)
            else:
                anahtar = ('cin', ch, c, alan.r)
                if anahtar not in self.bitmap:
                    t = self.cin.ucgenler(ch)
                    k = c / self.cin_em * alan.r
                    n = int(math.ceil(c * alan.r)) + 2
                    T = np.empty_like(t)
                    T[..., 0] = (t[..., 0] - self.cin_min[0]) * k + 1
                    T[..., 1] = (t[..., 1] - self.cin_min[1]) * k + 1
                    self.bitmap[anahtar] = ucgen_rasterla(T, n, n)
                alan.damga(self.bitmap[anahtar], uc - c / 2 - 1 / alan.r, v - c - 1 / alan.r, derin, 0.8)
            v -= c * 1.06

    def cin_olc(self, karakterler):
        T = np.concatenate([self.cin.ucgenler(ch).reshape(-1, 2) for ch in karakterler])
        self.cin_min = T.min(0)
        self.cin_em = (T.max(0) - T.min(0)).max()


def cince_temizle(metin):
    """Modern noktalama taşta yok: yalnızca CJK karakterleri ve □ (kayıp) kalır."""
    return [c for c in metin if c == '□' or (0x3400 <= ord(c) <= 0x9FFF) or (0xF900 <= ord(c) <= 0xFAFF)]


def tamga_ciz(alan, ad, u0, v0, genislik):
    t = TAMGA[ad]
    olc = genislik / t['oran']
    iz = alan.izgara(u0, u0 + genislik, v0, v0 + olc)
    if not iz:
        return
    dil, X, Y = iz
    ort = np.zeros(X.shape)
    for cizgi, kal in t['cizgiler']:
        c = [(u0 + x * olc, v0 + y * olc) for x, y in cizgi]
        d = kapsul_mesafe(X, Y, c)
        ort = np.maximum(ort, np.clip((kal * olc / 2 - d) * alan.r + 0.5, 0, 1))
    alan.oy(dil, ort, 0.006, 0.92)


def tac_alani_ciz(alan, st, s, yuz, ax2):
    """Taç: ortada kartuş (çerçeve kabarık, içi sığ), doğuda tamga; ejder pulları ve gözleri."""
    zc = st['zc']
    cx, kz, kw, kh = s['kartus']
    u_kay = ax2 if yuz == 'dogu' else -ax2
    u0, u1 = cx - kw / 2 + u_kay, cx + kw / 2 + u_kay
    v0, v1 = zc + kz, zc + kz + kh
    iz = alan.izgara(u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03)
    dil, X, Y = iz
    dis = np.maximum(np.maximum(u0 - X, X - u1), np.maximum(v0 - Y, Y - v1))
    cer = np.clip(1 - np.abs(dis + 0.012) / 0.013, 0, 1)
    alan.kabart(dil, np.clip(cer * 1.6, 0, 1), 0.003)
    ic = np.clip(-(dis + 0.026) * alan.r + 0.5, 0, 1)
    alan.oy(dil, ic, 0.003, 0.08)
    if yuz == 'dogu':
        oran = TAMGA[s['tamga']]['oran']
        gen = min(kw * 0.9, (kh * 0.85) * oran)
        yuk = gen / oran
        tamga_ciz(alan, s['tamga'], (u0 + u1) / 2 - gen / 2, (v0 + v1) / 2 - yuk / 2, gen)
    # ejderler: pul deseni (kemer biçimli sığ oluklar) ve göz çukuru
    for poli, e in st['ejder']:
        P = [(p.x + u_kay, zc + p.y) for p in poli]
        xs = [p[0] for p in P]
        ys = [p[1] for p in P]
        iz = alan.izgara(min(xs), max(xs), min(ys), max(ys))
        if not iz:
            continue
        dil, X, Y = iz
        ic = poligon_ic(X, Y, P).astype(np.float32)
        pul = 0.018
        gy = Y / pul
        gx = X / pul + 0.5 * (np.floor(gy) % 2)
        fx, fy = gx - np.floor(gx) - 0.5, gy - np.floor(gy)
        yay = np.abs(np.hypot(fx, fy * 0.9) - 0.5)
        alan.oy(dil, ic * np.clip(1 - yay / 0.11, 0, 1), 0.0016, 0.22)
        bas = e['cizgi'][-1]
        onceki = e['cizgi'][-2]
        tx, ty = bas[0] - onceki[0], bas[1] - onceki[1]
        L = math.hypot(tx, ty)
        tx, ty = tx / L, ty / L
        gz = (bas[0] + u_kay + tx * 0.012 - ty * 0.022, zc + bas[1] + ty * 0.012 + tx * 0.022)
        d = np.hypot(X - gz[0], Y - gz[1])
        alan.oy(dil, np.clip((0.014 - d) * alan.r + 0.5, 0, 1), 0.007, 0.85)
        # ağız çizgisi
        agiz = [(bas[0] + u_kay + tx * 0.05, zc + bas[1] + ty * 0.05), (bas[0] + u_kay - tx * 0.01 - ty * 0.004, zc + bas[1] - ty * 0.01 + tx * 0.004)]
        d = kapsul_mesafe(X, Y, agiz)
        alan.oy(dil, np.clip((0.004 - d) * alan.r + 0.5, 0, 1) * ic, 0.004, 0.6)


# ---------------------------------------------------------------------------------------------------------------
# Yazıt alanları
def yan_alanlari(a, g, k_yog, diz, veri):
    """Anıtın her yazıtlı yüzü için alan (yükseklik/koyuluk) üretir."""
    kod = a['kod']
    alanlar = {}
    yonler = YON_STEL if a['tur'] == 'stel' else YON_TON
    # yüz başına u ekseni ve kapsam: o yüze ait 'govde' yüzlerinin noktalarından
    for e, yon in yonler.items():
        n = EKSEN[e]
        U = Vector((0, 0, 1)).cross(n).normalized()
        noktalar = [p for f in g.yuzler if f['yon'] == yon for p in f['p']]
        if not noktalar:
            continue
        us = [p.dot(U) for p in noktalar]
        zs = [p.z for p in noktalar]
        w8 = max(f['w8'] for f in g.yuzler if f['yon'] == yon and f['parca'] == 'govde')
        r = 2.0 * k_yog * w8
        alanlar[yon] = Alan(U, min(us) - 0.02, max(us) + 0.02, min(zs) - 0.02, max(zs) + 0.02, r)
    tohum = sum(ord(c) for c in kod) * 101

    def sutunlar(yon, satirlar, u0, u1, v_alt, v_ust, sira, tonyukuk, ek_silik=0):
        """satirlar: metin listesi; ek_silik: sona eklenecek silik sütun sayısı."""
        al = alanlar[yon]
        n = len(satirlar) + ek_silik
        cw = (u1 - u0) / n
        # yüz geneli tavan: satırların ortanca sığma ölçeği (kısa satır dev harf olmasın, uzun satır sığsın)
        olcekler = sorted((v_ust - v_alt) / max(sum(j[2] for j in diz.jetonlar(m, tonyukuk)), 1e-6) for m in satirlar if m)
        tavan = olcekler[len(olcekler) // 2] if olcekler else 0.012
        for i in range(n):
            uc = (u1 - cw * (i + 0.5)) if sira == 'sag-sol' else (u0 + cw * (i + 0.5))
            if i < len(satirlar):
                diz.runik_sutun(al, uc, cw, v_ust, v_alt, satirlar[i], tavan, tonyukuk, tohum + i * 31)
            else:
                diz.silik_bant(al, uc - 0.36 * cw, uc + 0.36 * cw, v_alt, v_ust, tohum + i * 31)
        return cw, tavan

    rapor = {}
    if a['tur'] == 'stel':
        s, st = a['stel'], g.stel
        va = st['z0'] + s['yazit_alt']
        vu = va + s['yazit_boy']
        f_ust = (s['yazit_alt'] + s['yazit_boy']) / s['H']
        yari = lambda w0, w1: (w0 + (w1 - w0) * (vu - st['z0']) / (st['zc'] - st['z0'])) / 2
        hw = yari(s['w0'], s['w1']) - s['pah'] - 0.03
        ht = yari(s['t0'], s['t1']) - s['pah'] - 0.022
        y = veri['yuzler']
        rapor['dogu'] = sutunlar('dogu', [m['metin'] for m in y['dogu']], -hw, hw, va, vu, 'sag-sol', False)
        # dar yüzler (kuzey +X, güney -X); u ekseni yüz görünüşüne göre
        rapor['kuzey'] = sutunlar('kuzey', [m['metin'] for m in y['kuzey']], -ht, ht, va, vu, 'sag-sol', False)
        rapor['guney'] = sutunlar('guney', [m['metin'] for m in y['guney']], -ht, ht, va, vu, 'sag-sol', False)
        bati = alanlar['bati']
        tk = [m['metin'] for m in y.get('bati_turkce', [])]
        if kod == 'KT':
            # Çince 14 sütun sağdan sola; Türkçe ek satır en solda
            kar = cince_temizle(veri['cince']['metin'])
            diz.cin_olc(sorted(set(c for c in kar if c != '□')))
            tk_w = 0.05
            cu0 = -hw + tk_w + 0.01
            cw = (hw - cu0) / 14
            adet = math.ceil(len(kar) / 14)
            c = min(0.8 * cw, (vu - va) / (adet * 1.06))
            for i in range(14):
                diz.cince_sutun(bati, hw - cw * (i + 0.5), c, vu, kar[i * adet:(i + 1) * adet], tohum + 500 + i)
            diz.runik_sutun(bati, -hw + tk_w / 2, tk_w, vu, va, tk[0], 0.011, False, tohum + 900)
            rapor['bati'] = dict(cince_karakter=len(kar), sutun=14, karakter_boy=round(c, 4), turkce_ek=len(tk))
        else:
            # BK: Çince metin kaynaklarda yok → 14 düzenli silik sütun oluğu (harf yok); 7 Türkçe ek satır solda
            tk_w = 0.045 * len(tk)
            cu0 = -hw + tk_w + 0.012
            cw = (hw - cu0) / 14
            for i in range(14):
                uc = hw - cw * (i + 0.5)
                diz.silik_bant(bati, uc - 0.38 * cw, uc + 0.38 * cw, va, vu, tohum + 700 + i, derin=0.0012)
            for i, m in enumerate(tk):
                uc = -hw + tk_w - 0.045 * (i + 0.5)
                diz.runik_sutun(bati, uc, 0.045, vu, va, m, 0.011, False, tohum + 800 + i)
            rapor['bati'] = dict(silik_cince_sutun=14, turkce_ek=len(tk))
        for yuz in ('dogu', 'bati'):
            tac_alani_ciz(alanlar[yuz], st, s, yuz, st['ax2'])
    else:
        y = veri['yuzler']
        for yon, al in alanlar.items():
            # yazıt bandı yüzün en dar yüksekliğinde; Tonyukuk sütunları soldan sağa
            z_, t_, w_, cx_, cy_ = kesit_ara(a['halka'], a['yazit_ust'])
            yari = t_ / 2 if abs(al.U.x) > 0.5 else w_ / 2
            um = Vector((cx_, cy_, 0)).dot(al.U)
            u_lo, u_hi = um - yari + a['pah'] + 0.02, um + yari - a['pah'] - 0.02
            rapor[yon] = sutunlar(yon, [m['metin'] for m in y[yon]], u_lo, u_hi, a['yazit_alt'], a['yazit_ust'], 'sol-sag', True)
    return alanlar, rapor


# ---------------------------------------------------------------------------------------------------------------
# Atlas doldurma
def tas_rengi(kod):
    return np.array([(c / 255.0) for c in TAS[kod]])


def srgb_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def hex_kenar(x, y, R):
    s3 = math.sqrt(3)
    q = (2 / 3 * x) / R
    r = (-1 / 3 * x + s3 / 3 * y) / R
    cx, cz = q, r
    cy = -cx - cz
    rx, ry, rz = np.round(cx), np.round(cy), np.round(cz)
    dx, dy, dz = np.abs(rx - cx), np.abs(ry - cy), np.abs(rz - cz)
    m1 = (dx > dy) & (dx > dz)
    m2 = ~m1 & (dy > dz)
    m3 = ~m1 & ~m2
    rx = np.where(m1, -ry - rz, rx)
    rz = np.where(m3, -rx - ry, rz)
    hx = R * 1.5 * rx
    hy = R * s3 * (rz + rx / 2)
    lx, ly = np.abs(x - hx), np.abs(y - hy)
    return R * s3 / 2 - np.maximum(ly, lx * s3 / 2 + ly / 2)


def oluk(d, gen):
    """Mesafe → V kesitli oluk örtüsü."""
    return np.clip(1 - d / gen, 0, 1) ** 1.5


def atlas_doldur(govdeler, alanlar_hepsi, kaideler):
    S = ATLAS
    renk = np.zeros((S, S, 3), np.float32)
    renk[:] = srgb_lin(tas_rengi('KT'))
    Hm = np.zeros((S, S), np.float32)
    D = np.full((S, S), 100.0, np.float32)
    for g in govdeler:
        kod = g.kod
        taban = srgb_lin(tas_rengi(kod))
        alanlar = alanlar_hepsi.get(kod, {})
        tohum = sum(ord(c) for c in kod)
        for f in g.yuzler:
            w, h, d = f['rw'], f['rh'], f['d']
            xs = (np.arange(w) + 0.5 - PAD) / d + f['umin']
            ys = (np.arange(h) + 0.5 - PAD) / d + f['vmin']
            Uu, Vv = np.meshgrid(xs, ys)
            O, U, V = f['O'], f['U'], f['V']
            P = np.empty((h, w, 3))
            for i in range(3):
                P[..., i] = O[i] + U[i] * Uu + V[i] * Vv
            # taş: büyük ölçekli ton + ince damar, çok hafif
            n1 = fbm(P, ((1.3, 1.0), (4.1, 0.55), (13.0, 0.3)), tohum)
            n2 = deger_gurultu(P, 90.0, tohum + 5)
            ton = 0.93 + 0.14 * (n1 - 0.5) * 2 * 0.5 + 0.035 * (n2 - 0.5)
            sicak = (n1 - 0.5) * 0.04
            col = np.empty((h, w, 3))
            col[..., 0] = taban[0] * ton * (1 + sicak)
            col[..., 1] = taban[1] * ton
            col[..., 2] = taban[2] * ton * (1 - sicak)
            # ince taneli gürültü yalnız albedoda; yükseklikte yalnız yumuşak dalga (normal PNG'si şişmesin)
            Hh = (deger_gurultu(P, 35.0, tohum + 9) - 0.5) * 0.0007
            K = np.zeros((h, w))
            # küçük kırıklar: seyrek, sığ (ağır aşınma yok)
            kir = deger_gurultu(P, 18.0, tohum + 21)
            cip = np.clip((kir - 0.86) / 0.06, 0, 1)
            Hh -= cip * 0.0018
            K = np.maximum(K, cip * 0.12)
            if f['yon'] and f['yon'] in alanlar:
                al = alanlar[f['yon']]
                uu = P[..., 0] * al.U.x + P[..., 1] * al.U.y + P[..., 2] * al.U.z
                ah, ak = al.ornekle(uu, P[..., 2], olcek=al.r / d)
                Hh = Hh + ah
                K = np.maximum(K, ak)
            parca = f['parca']
            if kod.endswith('_kaide'):
                kb = kaideler[kod]
                Hh, K = kaide_detay(kb, parca, P, Hh, K)
            col = col * (1 - 0.62 * K)[..., None]
            # kabartmanın üstü hafif açık (aşınmış yüzey), oyuk koyu
            col = col * (1 + np.clip(Hh, 0, 0.004)[..., None] * 25)
            y0, x0 = f['ry'], f['rx']
            renk[y0:y0 + h, x0:x0 + w] = col
            Hm[y0:y0 + h, x0:x0 + w] = Hh
            D[y0:y0 + h, x0:x0 + w] = d
    # normal: yükseklikten (teğet uzayı, yeşil = +V, OpenGL/glTF)
    gx = np.zeros_like(Hm)
    gy = np.zeros_like(Hm)
    gx[:, 1:-1] = (Hm[:, 2:] - Hm[:, :-2]) / 2 * D[:, 1:-1]
    gy[1:-1, :] = (Hm[2:, :] - Hm[:-2, :]) / 2 * D[1:-1, :]
    gx = np.clip(gx, -2.5, 2.5)
    gy = np.clip(gy, -2.5, 2.5)
    N = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    return lin_srgb(renk), N


def kaide_detay(kb, parca, P, Hh, K):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    if parca == 'kabuk':
        halka = kb.kabuk['halka']
        z_kenar = halka[2][0]
        ust = z > z_kenar + 0.005
        # üstte altıgen pullar (plan düzleminde), kenar bandında dilim pulları, aralarında yatay oluk
        hk = hex_kenar(x, y - 0.02, kb.R)
        o1 = oluk(np.abs(hk), 0.012) * ust
        A, B = kb.kabuk['A'], kb.kabuk['B']
        aci = np.arctan2(y / B, x / A)
        dil = (aci / (2 * math.pi) * kb.dilim) % 1.0
        o2 = oluk(np.minimum(dil, 1 - dil) * 2 * math.pi / kb.dilim * A, 0.012) * (~ust) * (z > halka[0][0] + 0.02)
        o3 = oluk(np.abs(z - z_kenar), 0.010)
        o = np.maximum(np.maximum(o1, o2), o3)
        Hh = Hh - 0.0055 * o
        K = np.maximum(K, 0.75 * o)
    elif parca == 'bas':
        b = kb.bas
        for sx in (1, -1):
            d = np.sqrt((x - sx * b['x_goz']) ** 2 + (y - b['y_goz']) ** 2 + (z - b['z_goz']) ** 2)
            g = np.clip((0.024 - d) / 0.006, 0, 1)
            Hh = Hh - 0.008 * g
            K = np.maximum(K, 0.85 * g)
            # göz kapağı halkası
            hal = oluk(np.abs(d - 0.032), 0.006)
            Hh = Hh - 0.003 * hal
            K = np.maximum(K, 0.4 * hal)
            dn = np.sqrt((x - sx * 0.03) ** 2 + (y - b['y_burun']) ** 2 + (z - b['z_burun'] - 0.025) ** 2)
            n_ = np.clip((0.011 - dn) / 0.004, 0, 1)
            Hh = Hh - 0.005 * n_
            K = np.maximum(K, 0.8 * n_)
        agiz = oluk(np.abs(z - b['z_agiz']), 0.006) * (y > b['y_burun'] - 0.16)
        Hh = Hh - 0.004 * agiz
        K = np.maximum(K, 0.7 * agiz)
    elif parca == 'ayak':
        for a in kb.ayak:
            m = a['m']
            dx, dy = x - m.x, y - m.y
            r = np.hypot(dx, dy)
            aci = np.arctan2(dy, dx) - a['yon']
            aci = (aci + math.pi) % (2 * math.pi) - math.pi
            for t in (-0.5, 0.0, 0.5):
                o = oluk(np.abs(aci - t) * r, 0.008) * (z < 0.07) * (r > 0.05) * (np.abs(aci) < 0.9)
                Hh = Hh - 0.005 * o
                K = np.maximum(K, 0.6 * o)
    return Hh, K


def png_yaz(yol, rgb):
    """Deterministik 8 bit RGB PNG (zaman damgası yok). rgb: (h, w, 3) [0,1], satır 0 = altta (Blender düzeni)."""
    a = np.clip(np.round(rgb * 255), 0, 255).astype(np.uint8)[::-1]
    h, w, _ = a.shape
    satir = a.reshape(h, w * 3).astype(np.int16)
    # 'Sub' süzgeci (tip 1): bayt - soldaki pikselin aynı kanalı
    fark = satir.copy()
    fark[:, 3:] = satir[:, 3:] - satir[:, :-3]
    ham = np.concatenate([np.ones((h, 1), np.uint8), (fark % 256).astype(np.uint8)], axis=1).tobytes()

    def parca(tip, veri):
        return struct.pack('>I', len(veri)) + tip + veri + struct.pack('>I', zlib.crc32(tip + veri) & 0xFFFFFFFF)

    with open(yol, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + parca(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                + parca(b'IDAT', zlib.compress(ham, 9)) + parca(b'IEND', b''))


# ---------------------------------------------------------------------------------------------------------------
# Blender nesneleri
def malzeme_yap():
    m = bpy.data.materials.new('M_Orkhon_Tas')
    m.use_backface_culling = True     # glTF doubleSided=false: kapalı taş, arka yüz çizilmez
    try:
        m.use_nodes = True
    except (AttributeError, TypeError):
        pass
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value = PURUZ
    bsdf.inputs['Metallic'].default_value = 0.0
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.25
    renk = nt.nodes.new('ShaderNodeTexImage')
    renk.image = bpy.data.images.load(os.path.join(DOKU_DIZIN, RENK_PNG))
    normal = nt.nodes.new('ShaderNodeTexImage')
    normal.image = bpy.data.images.load(os.path.join(DOKU_DIZIN, NORMAL_PNG))
    normal.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(renk.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(normal.outputs['Color'], nm.inputs['Color'])
    nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def nesne_yap(g, malzeme, koleksiyon):
    me = bpy.data.meshes.new(g.ad)
    bm = bmesh.new()
    uvk = bm.loops.layers.uv.new('UVMap')
    S = ATLAS
    for f in g.yuzler:
        vs = [bm.verts.new(p) for p in f['p']]
        yuz = bm.faces.new(vs)
        yuz.smooth = False
        for lp, (u, v) in zip(yuz.loops, f['uvm']):
            lp[uvk].uv = ((f['rx'] + PAD + (u - f['umin']) * f['d']) / S, (f['ry'] + PAD + (v - f['vmin']) * f['d']) / S)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(malzeme)
    ob = bpy.data.objects.new(g.ad, me)
    koleksiyon.objects.link(ob)
    return ob


def carpisma_yap(ad, noktalar, koleksiyon):
    bm = bmesh.new()
    for p in noktalar:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(ad)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(ad, me)
    ob.display_type = 'WIRE'
    koleksiyon.objects.link(ob)
    return ob


def glb_doku_bagla(yol):
    """Dokular paylaşımlı (assets_src/orhun/dokular/): glb'deki malzemeye göreli URI ile bağlanır, gömülmez."""
    b = open(yol, 'rb').read()
    jlen = struct.unpack_from('<I', b, 12)[0]
    j = json.loads(b[20:20 + jlen].decode('utf-8'))
    geri = b[20 + jlen:]
    j['images'] = [{'uri': f'../dokular/{RENK_PNG}', 'mimeType': 'image/png', 'name': 'orhun_renk'},
                   {'uri': f'../dokular/{NORMAL_PNG}', 'mimeType': 'image/png', 'name': 'orhun_normal'}]
    j['samplers'] = [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}]
    j['textures'] = [{'sampler': 0, 'source': 0}, {'sampler': 0, 'source': 1}]
    for m in j['materials']:
        pbr = m.setdefault('pbrMetallicRoughness', {})
        pbr['baseColorTexture'] = {'index': 0}
        pbr.pop('baseColorFactor', None)
        pbr['metallicFactor'] = 0.0
        pbr['roughnessFactor'] = PURUZ
        m['normalTexture'] = {'index': 1}
    jb = json.dumps(j, separators=(',', ':'), ensure_ascii=False, sort_keys=True).encode('utf-8')
    jb += b' ' * ((4 - len(jb) % 4) % 4)
    toplam = 12 + 8 + len(jb) + len(geri)
    with open(yol, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, toplam) + struct.pack('<II', len(jb), 0x4E4F534A) + jb + geri)


def secim(nesneler):
    bpy.ops.object.select_all(action='DESELECT')
    for o in nesneler:
        o.select_set(True)
    bpy.context.view_layer.objects.active = nesneler[0]


def ucgen_say(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


# ---------------------------------------------------------------------------------------------------------------
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.0
    for d in (DOKU_DIZIN, GLB_DIZIN, FBX_DIZIN, ONIZLEME_DIZIN):
        os.makedirs(d, exist_ok=True)

    # 1. geometri
    govdeler, kaideler, stel_g = [], {}, {}
    for a in ANITLAR:
        if a['tur'] == 'stel':
            g = stel_yap(a)
            kb = kaplumbaga_yap(a)
            kb.R, kb.dilim = a['kaide']['kabuk_R'], a['kaide']['dilim']
            govdeler += [g, kb]
            kaideler[kb.kod] = kb
            stel_g[a['kod']] = g
        else:
            g = tas_yap(a)
            govdeler.append(g)
            stel_g[a['kod']] = g

    # 2. atlas yerleşimi
    k = atlas_yerlestir(govdeler)
    print(f'[orhun] atlas k = {k} px/m (KT doğu yazıtı {k * AGIRLIK[("KT", "dogu")]:.0f} px/m)')

    # 3. yazıt alanları
    turk = Glifler(os.path.join(FONT_DIZIN, 'NotoSansOldTurkic-Regular.ttf'))
    cin = Glifler(os.path.join(FONT_DIZIN, 'NotoSerifTC-Orhun-altkume.otf'))
    diz = YaziDizgici(turk, cin)
    veriler = {a['kod']: json.load(open(os.path.join(METIN_DIZIN, a['metin'] + '.json'), encoding='utf-8')) for a in ANITLAR}
    diz.turk_yukseklik([m['metin'] for v in veriler.values() for l in v['yuzler'].values() for m in l])
    alanlar_hepsi, rapor = {}, {}
    for a in ANITLAR:
        al, rp = yan_alanlari(a, stel_g[a['kod']], k, diz, veriler[a['kod']])
        alanlar_hepsi[a['kod']] = al
        rapor[a['kod']] = rp
    turk.sil()
    cin.sil()

    # 4. atlas
    renk, N = atlas_doldur(govdeler, alanlar_hepsi, kaideler)
    png_yaz(os.path.join(DOKU_DIZIN, RENK_PNG), renk)
    png_yaz(os.path.join(DOKU_DIZIN, NORMAL_PNG), N * 0.5 + 0.5)
    del alanlar_hepsi

    # 5. nesneler
    malzeme = malzeme_yap()
    nesneler, ozet = {}, {}
    for a in ANITLAR:
        kol = bpy.data.collections.new(a['ad'])
        sc.collection.children.link(kol)
        g = stel_g[a['kod']]
        ob = nesne_yap(g, malzeme, kol)
        liste = [ob]
        ucx = []
        if a['tur'] == 'stel':
            kb = kaideler[a['kod'] + '_kaide']
            obk = nesne_yap(kb, malzeme, kol)
            liste.append(obk)
            govde_n = g.parca_nokta['govde'] + g.parca_nokta['zivana']
            tac_n = g.parca_nokta['tac'] + g.parca_nokta['tac_kenar'] + g.parca_nokta['ejder']
            ucx += [carpisma_yap(f'UCX_{a["ad"]}_00', govde_n, kol), carpisma_yap(f'UCX_{a["ad"]}_01', tac_n, kol),
                    carpisma_yap(f'UCX_{kb.ad}_00', [p for f in kb.yuzler for p in f['p']], kol)]
        else:
            ucx.append(carpisma_yap(f'UCX_{a["ad"]}_00', [p for f in g.yuzler for p in f['p']], kol))
        nesneler[a['kod']] = (liste, ucx)
        for o in liste:
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            ozet[o.name] = dict(ucgen=ucgen_say(o), min_z=round(min(p.z for p in bb), 4), max_z=round(max(p.z for p in bb), 4),
                                gen_x=round(max(p.x for p in bb) - min(p.x for p in bb), 3), der_y=round(max(p.y for p in bb) - min(p.y for p in bb), 3))

    # 6. dışa aktarım
    for a in ANITLAR:
        liste, ucx = nesneler[a['kod']]
        secim(liste)
        yol = os.path.join(GLB_DIZIN, a['dosya'] + '.glb')
        bpy.ops.export_scene.gltf(
            filepath=yol, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
            export_texcoords=True, export_normals=True, export_tangents=False, export_materials='EXPORT',
            export_image_format='NONE', export_animations=False, export_skins=False, export_morph=False,
            export_cameras=False, export_lights=False, export_extras=False)
        glb_doku_bagla(yol)
        secim(liste + ucx)
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(FBX_DIZIN, a['dosya'] + '.fbx'), use_selection=True, object_types={'MESH'},
            axis_forward='-Z', axis_up='Y', apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE',
            mesh_smooth_type='FACE', use_mesh_modifiers=True, path_mode='RELATIVE', embed_textures=False,
            bake_anim=False, add_leaf_bones=False, use_custom_props=False)

    # 7. .blend (önizleme sahnesinden önce: dosyada yalnız anıtlar ve çarpışma kabukları)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_YOLU, compress=True, relative_remap=True)

    print('[orhun] ÖZET ' + json.dumps(dict(k=k, nesne=ozet, yazit=rapor), ensure_ascii=False, sort_keys=True))
    if ONIZLEME:
        import importlib.util
        spec = importlib.util.spec_from_file_location('orhun_onizleme', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'orhun_onizleme.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for a in ANITLAR:
            for o in nesneler[a['kod']][1]:
                o.hide_render = True    # çarpışma kabukları çekimde görünmez
        mod.onizle({a['kod']: nesneler[a['kod']][0] for a in ANITLAR}, ONIZLEME_DIZIN)


main()
