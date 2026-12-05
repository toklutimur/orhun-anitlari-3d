# README'lerde geçen her yolun repoda var olduğunu denetler (sistem Python'u, bağımlılıksız):
#   python araclar/readme_yollari.py
# Kapsam: Markdown bağlantı/görsel hedefleri ve ters tırnaklı yol benzeri ifadeler. `<anıt>` dört anıt klasörüyle
# açılır, `*` glob'dur; klasörsüz dosya adı (`OFL.txt`) repoda herhangi bir yerde aranır. `//` ya da `../` ile
# başlayanlar dosya içi göreli bağlantılardır (dogrula.py denetler), `.blend` gibi yalın uzantılar ve oyun reposu
# yolları (`OYUN_REPOSU`) atlanır. Eksik varsa çıkış kodu 1.
import glob
import os
import re
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANITLAR = ['kul-tigin', 'bilge-kagan', 'tonyukuk-1', 'tonyukuk-2']
# Oyun reposundaki yollar (betikler/README.md betiklerin oradaki yerini anlatır); bu repoda aranmaz.
OYUN_REPOSU = ('tools/', 'assets_src/')
UZANTI = re.compile(r'\.(py|mjs|md|blend|glb|fbx|png|jpg|txt|json|ttf|otf)$')


def var_mi(yol, taban):
    adaylar = [yol.replace('<anıt>', a) for a in ANITLAR] if '<anıt>' in yol else [yol]
    for y in adaylar:
        if '/' not in y.rstrip('/'):
            if not glob.glob(os.path.join(KOK, '**', y), recursive=True) and not os.path.exists(os.path.join(taban, y)):
                return False
        elif not glob.glob(os.path.join(taban, y)) and not glob.glob(os.path.join(KOK, y)):
            return False
    return True


eksik = 0
toplam = 0
for md in ['README.md', 'betikler/README.md']:
    taban = os.path.dirname(os.path.join(KOK, md))
    metin = open(os.path.join(KOK, md), encoding='utf-8').read()
    metin_kodsuz = re.sub(r'```.*?```', '', metin, flags=re.S)
    yollar = set(re.findall(r'\]\(([^)\s]+)\)', metin_kodsuz))
    yollar = {y for y in yollar if not y.startswith('http')}
    for t in re.findall(r'`([^`\s]+)`', metin_kodsuz):
        if t.startswith(('//', '../../', '../dokular', '/', '.')) and not t.startswith('../araclar'):
            continue
        if t.startswith(OYUN_REPOSU):
            continue
        if ('/' in t or UZANTI.search(t)) and not t.startswith(('http', 'UCX_')):
            yollar.add(t)
    for y in sorted(yollar):
        toplam += 1
        ok = var_mi(y, taban)
        eksik += not ok
        print(('OK    ' if ok else 'EKSIK ') + f'{md}: {y}')
print(f'SONUC: {toplam} yol, {eksik} eksik')
sys.exit(1 if eksik else 0)
