# Kül Tigin batı yüzünün Çince metni için Noto Serif TC'nin alt kümesini çıkarır (yalnızca metinde geçen karakterler).
# Tam font ~8 MB; repoya yalnızca alt küme girer (OFL 1.1 türev çalışmaya izin verir, Noto'da ayrılmış ad yok).
# Kullanım (sistem Python'u + fontTools; Blender gerekmez, tek seferlik):
#   python tools/orhun/cince-altkume.py <NotoSerifTC-Regular.otf>
# Tam font: https://github.com/notofonts/noto-cjk/raw/main/Serif/SubsetOTF/TC/NotoSerifTC-Regular.otf
import json
import os
import sys

from fontTools import subset

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
METIN = os.path.join(KOK, 'assets_src', 'orhun', 'metin', 'kul-tigin.json')
CIKTI = os.path.join(KOK, 'assets_src', 'orhun', 'font', 'NotoSerifTC-Orhun-altkume.otf')

veri = json.load(open(METIN, encoding='utf-8'))['cince']
karakterler = sorted({c for c in veri['baslik'] + veri['metin'] if ord(c) > 0x2E80 and c != '□'})
secenek = subset.Options()
secenek.layout_features = []
secenek.name_IDs = ['*']
secenek.notdef_outline = True
font = subset.load_font(sys.argv[1], secenek)
s = subset.Subsetter(secenek)
s.populate(unicodes=[ord(c) for c in karakterler])
s.subset(font)
cmap = font.getBestCmap()
eksik = [c for c in karakterler if ord(c) not in cmap]
subset.save_font(font, CIKTI, secenek)
print(f'{len(karakterler)} karakter, eksik {len(eksik)} {"".join(eksik)} -> {CIKTI} ({os.path.getsize(CIKTI)} bayt)')
