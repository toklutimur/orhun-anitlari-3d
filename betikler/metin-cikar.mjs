// Orhun anıtlarının yazıt metnini araştırma notundan (belgu.org Turik Bitig kayıtları + zh.wikipedia Çince metni)
// assets_src/orhun/metin/<anıt>.json'a çıkarır. Runlar ELLE YAZILMAZ: notun "U :" satırı birebir kopyalanır.
// Kullanım: node tools/orhun/metin-cikar.mjs <orhun-arastirma.md>
// Not dosyası repoda değil (oturum araştırması); çıktı JSON'ları repodadır ve üreteç (tools/blender/orhun_anitlar.py)
// yalnızca onları okur. Deterministik: aynı not → aynı JSON.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const KOK = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
const CIKTI = join(KOK, 'assets_src/orhun/metin');

const notYolu = process.argv[2];
if (!notYolu) { console.error('kullanım: node tools/orhun/metin-cikar.mjs <orhun-arastirma.md>'); process.exit(2); }
const satirlar = readFileSync(notYolu, 'utf8').split(/\r?\n/);

// "### KT-E1  (belgu.org line label 01BT) [..]" başlıkları ve altındaki "U :" satırı
const kayitlar = [];
let acik = null;
for (const s of satirlar) {
  const b = s.match(/^### ((?:KT|BK|TON)-\S+)(?: \(continuous no\. (\d+)\))?\s+\(belgu\.org line label (\w+)\)\s*(.*)$/);
  if (b) { acik = { id: b[1], etiket: b[3], surekli: b[2] ? Number(b[2]) : null, not: b[4].replace(/^\[|\]$/g, '') || null, metin: null }; kayitlar.push(acik); continue; }
  if (s.startsWith('## ') || s.startsWith('### ')) { acik = null; continue; }
  if (acik && acik.metin === null && s.startsWith('U : ')) {
    const u = s.slice(4).trim();
    // Kaynakta Unicode yoksa (eski font çizimi) satır boş kalır: silik sütun olur, uydurulmaz
    acik.metin = /^\(NO UNICODE/.test(u) ? '' : u;
  }
}
for (const k of kayitlar) if (k.metin === null) k.metin = '';

// Yazıtta izin verilen karakterler: Eski Türk harfleri, ':' kelime ayıracı, '·' okunamayan harf, '…' boşluk, ' '
for (const k of kayitlar)
  for (const ch of k.metin)
    if (!((ch.codePointAt(0) >= 0x10c00 && ch.codePointAt(0) <= 0x10c4f) || ':·… '.includes(ch)))
      throw new Error(`${k.id}: beklenmeyen karakter ${JSON.stringify(ch)}`);

// Çince (KT batı yüzü): bölüm 4.1b, başlık satırı ve tek parça metin
const cinceBas = satirlar.findIndex((s) => s.startsWith('### 4.1b'));
const cinceBaslik = satirlar[cinceBas + 1].replace(/^Title:\s*/, '').replace(/\s*\(.*$/, '').trim();
const cinceMetin = satirlar[cinceBas + 2].trim();

const sec = (onek) => kayitlar.filter((k) => k.id.startsWith(onek));
const sade = (k) => ({ id: k.id, etiket: k.etiket, ...(k.surekli ? { surekli: k.surekli } : {}), ...(k.not ? { not: k.not } : {}), metin: k.metin });
// Numaralı satırlar yüzün sütunlarıdır; kaynağın başıboş etiketleri (KT-N48x, BK-S?47T, BK-N?74T) ayrı listelenir
const basibos = (k) => /x$|\?47T$|\?74T$/.test(k.id);

const KAYNAK_NOTU = 'Runlar belgu.org Turik Bitig sayfasındaki Unicode okumadan (TBYK I/1, Bazylkhan 2005) birebir kopyalandı; '
  + "':' kelime ayıracı, '·' okunamayan harf, '…' kaynaktaki boşluk. Hiçbir satır tamamlanmadı ya da tahmin edilmedi.";

const anitlar = {
  'kul-tigin': {
    ad: 'Kül Tigin', kaynak: 'https://belgu.org/en/f/tb-8/',
    yuzler: {
      dogu: sec('KT-E').map(sade),
      kuzey: sec('KT-N').filter((k) => !basibos(k)).map(sade),
      guney: sec('KT-S').map(sade),
      bati_turkce: sec('KT-W-edge').map(sade),
    },
    basibos: sec('KT-N').filter(basibos).map(sade),
    kaplumbaga: sec('KT-turtle').map(sade),
    cince: {
      kaynak: 'https://zh.wikipedia.org/wiki/闕特勤碑',
      not: "Chen Lu 1916 kopyası (《止室筆記》 s.147-153); '□' kayıp/okunamayan karakter. Taşta 14 sütun (belgu TB-8).",
      baslik: cinceBaslik, metin: cinceMetin,
    },
  },
  'bilge-kagan': {
    ad: 'Bilge Kağan', kaynak: 'https://belgu.org/en/f/tb-10/',
    yuzler: {
      dogu: sec('BK-E').map(sade),
      guney: sec('BK-S').filter((k) => !basibos(k)).map(sade),
      kuzey: sec('BK-N').filter((k) => !basibos(k)).map(sade),
      bati_turkce: sec('BK-W-edge').map(sade),
    },
    basibos: [...sec('BK-S'), ...sec('BK-N')].filter(basibos).map(sade),
    cince: { kaynak: null, not: 'Bilge Kağan Çince yüzünün hiçbir karakteri erişilen kaynaklarda bulunamadı (yüz büyük ölçüde silik). Karakter UYDURULMAZ: yüz silik yazı alanı olarak işlenir.' },
  },
  'tonyukuk-1': {
    ad: 'Tonyukuk I', kaynak: 'https://belgu.org/en/f/tb-12/',
    yuzler: { bati: sec('TON-I-W').map(sade), guney: sec('TON-I-S').map(sade), dogu: sec('TON-I-E').map(sade), kuzey: sec('TON-I-N').map(sade) },
  },
  'tonyukuk-2': {
    ad: 'Tonyukuk II', kaynak: 'https://belgu.org/en/f/tb-12/',
    yuzler: { bati: sec('TON-II-W').map(sade), guney: sec('TON-II-S').map(sade), dogu: sec('TON-II-E').map(sade), kuzey: sec('TON-II-N').map(sade) },
  },
};

mkdirSync(CIKTI, { recursive: true });
for (const [ad, a] of Object.entries(anitlar)) {
  const veri = { anit: a.ad, kaynak: a.kaynak, kaynak_notu: KAYNAK_NOTU, ...a };
  delete veri.ad;
  writeFileSync(join(CIKTI, `${ad}.json`), JSON.stringify(veri, null, 1) + '\n');
  const sayi = Object.entries(a.yuzler).map(([y, l]) => `${y} ${l.length}`).join(', ');
  console.log(`${ad}: ${sayi}`);
}
