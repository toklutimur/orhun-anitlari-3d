# Orhun Anıtları 3D (low-poly, oyuna hazır)

![Dört anıt yan yana, 1,80 m insan ölçüsüyle](onizleme/04-uc-ceyrek.jpg)

Göktürk dönemi (8. yüzyıl) dört Orhun anıtının low-poly 3D modelleri: **Kül Tigin** ve **Bilge Kağan** dikili
taşları (kaplumbağa kaideleriyle), **Tonyukuk I** ve **Tonyukuk II**. Anıtlar müze kalıntısı olarak değil,
8. yüzyıldaki **bütün** halleriyle modellendi (kırık, demir destek, platform, sundurma yok). Yüzlerdeki yazıt,
belgu.org Turik Bitig'in Unicode satırlarından Eski Türk yazısıyla (Noto Sans Old Turkic) oyma olarak dokuya
işlendi; hiçbir harf uydurulmadı.

> **English summary.** Low-poly, game-ready models of the four 8th-century Orkhon monuments (Kül Tigin and Bilge
> Kagan steles with their turtle bases, Tonyukuk I and II), reconstructed whole rather than as ruins. The Old Turkic
> inscriptions are carved into a shared 2048² colour + normal atlas from the belgu.org Unicode transcriptions
> (nothing invented). Each monument ships as `.blend` (with UCX collision), `.glb` and `.fbx`. Blender is Z-up and
> metric; glTF faces the main inscription to +Z; origins sit on the ground and a stele shares its origin with its
> base. Fonts are SIL OFL 1.1, the inscription texts are public domain, and the 3D models are all rights reserved
> (© toklutimur).

## Anıtlar

| Anıt | Dosyalar | Önizleme |
|---|---|---|
| Kül Tigin (732) | [`anitlar/kul-tigin/`](anitlar/kul-tigin/) | [önden](anitlar/kul-tigin/onizleme-on.jpg), [üç çeyrek](anitlar/kul-tigin/onizleme-uc-ceyrek.jpg) |
| Bilge Kağan (735) | [`anitlar/bilge-kagan/`](anitlar/bilge-kagan/) | [önden](anitlar/bilge-kagan/onizleme-on.jpg), [üç çeyrek](anitlar/bilge-kagan/onizleme-uc-ceyrek.jpg) |
| Tonyukuk I | [`anitlar/tonyukuk-1/`](anitlar/tonyukuk-1/) | [önden](anitlar/tonyukuk-1/onizleme-on.jpg), [üç çeyrek](anitlar/tonyukuk-1/onizleme-uc-ceyrek.jpg) |
| Tonyukuk II | [`anitlar/tonyukuk-2/`](anitlar/tonyukuk-2/) | [önden](anitlar/tonyukuk-2/onizleme-on.jpg), [üç çeyrek](anitlar/tonyukuk-2/onizleme-uc-ceyrek.jpg) |

### Ölçüler (model ↔ kaynak) ve üçgen sayıları

| Nesne | Üçgen | Bütçe | Model ölçüsü (m) | Kaynak ölçüsü (m) |
|---|---|---|---|---|
| `SM_Orkhon_KulTigin` | 540 | 300-600 | görünen boy 3,35 (+0,07 zıvana); en 1,32 → 1,22; kalınlık 0,46 → 0,44; taç 0,685 | 3,35 (belgu TB-8; Durmuş 3,75 çelişkili); 1,32/1,22; 0,44-0,46 |
| `SM_Orkhon_KulTigin_Base` | 365 | 300-700 | boy 2,27 (baş+kuyruk dahil); kabuk eni 1,33, ayaklarla 1,49; yükseklik 0,57 | 2,26 × 1,33 × 0,57 (TB-9; sıra varsayımı) |
| `SM_Orkhon_BilgeKagan` | 516 | 300-600 | görünen boy 3,60; en 1,24 → 1,15; kalınlık 0,50 → 0,47; taç 0,90 | 3,45-3,69; 1,16-1,74; 0,463-0,53 (TB-10) |
| `SM_Orkhon_BilgeKagan_Base` | 345 | 300-700 | boy 2,28; kabuk eni 1,30, ayaklarla 1,50; yükseklik 0,55 | 2,29 uzunluk (TB-10); 0,72 en kaynakta akla yatkın değil, KT oranı kullanıldı |
| `SM_Orkhon_Tonyukuk_01` | 138 | 100-250 | boy 2,43; en 0,64 → 0,20 (yuvarlak tepe); kalınlık 0,38 → 0,32 | 2,43; 0,45-0,64; 0,32-0,38 (TB-12) |
| `SM_Orkhon_Tonyukuk_02` | 136 | 100-250 | boy 2,10-2,17 (eğik düz tepe); en 0,50 → 0,44; kalınlık 0,29 → 0,26 | 2,15-2,17; 0,45-0,50; 0,28 (TB-12, tr.wikipedia) |

Hepsi bütçe içinde. Kaplumbağaların ayakları kabuğun 1,33/1,30 m'lik eninden dışa taşar (genişlik 1,49/1,50 m):
ayaklar kabuk altına sıkıştırılınca üç çeyrekten okunmuyordu. Üçgen sayıları glb'lerden ölçülür:
`araclar/dogrula.py` bu tabloyu her glb ile karşılaştırır.

## Dosya düzeni

| Yol | İçerik |
|---|---|
| `anitlar/<anıt>/<anıt>.blend` | Yalnız o anıt: dikili taş, varsa kaidesi ve UCX çarpışma kabukları; dokular `//../../dokular/` göreli yolla |
| `anitlar/<anıt>/<anıt>.glb` | glTF 2.0 ikili; KT/BK'de taş + kaide ayrı adlı düğüm; çarpışma kabuğu yok; dokular `../../dokular/` göreli URI |
| `anitlar/<anıt>/<anıt>.fbx` | FBX (UCX kabukları dahil), dokular göreli yolla, gömülü değil |
| `anitlar/<anıt>/onizleme-*.jpg` | Anıt başına iki çekim (önden, üç çeyrek), yanında 1,80 m insan ölçüsü |
| `blend/orhun-anitlar.blend` | Ana dosya: dört anıtın koleksiyonları (taşlar, kaideler, UCX), tek malzeme `M_Orkhon_Tas` |
| `dokular/` | Ortak atlas: `orhun_renk.png` (sRGB), `orhun_normal.png` (teğet uzayı, OpenGL/glTF yeşil +V), 2048² |
| `onizleme/` | Dört anıtın toplu çekimleri (aşağıda) |
| `metin/` | Anıt başına yazıt verisi: satır kimliği, belgu etiketi, kaynak URL, Unicode metin |
| `font/` | Noto Sans Old Turkic (`OFL.txt`), Noto Serif TC alt kümesi (`OFL-NotoSerifTC.txt`) |
| `betikler/` | Modelleri üreten betikler, oyun reposundan değiştirilmeden kopya (bkz. `betikler/README.md`) |
| `araclar/` | Bu reponun araçları: `ayir.py` (ana .blend'i anıtlara ayırır), `onizle.py` (anıt önizlemeleri), `dogrula.py` (denetim) |

Dört anıtın klasör adları: `anitlar/kul-tigin/`, `anitlar/bilge-kagan/`, `anitlar/tonyukuk-1/`, `anitlar/tonyukuk-2/`.
Toplam ~10,9 MB (dokular 8,4 MB, önizlemeler 1,3 MB, glb'ler 0,14 MB); en büyük dosya `dokular/orhun_normal.png`
(5,1 MB). Git LFS gerekmez.

## İçe aktarım notları

- **Blender:** metrik, 1 BU = 1 m, Z yukarı; döndürme/ölçek uygulanmış; orijin zemin temas noktasında. Dikili taş ve
  kaidesi **aynı** orijini paylaşır: ikisi aynı noktaya konunca taşın zıvanası eyerdeki yuvaya oturur.
- **glTF:** +Y yukarı, ana yazıtlı yüz **+Z**'ye bakar. KT/BK'de ana yüz doğu (Eski Türkçe) yüzüdür; Tonyukuk'ta
  metnin başladığı batı yüzü (dar yüz). Dokular gömülü değil: dört glb aynı 8 MB atlası tekrarlamasın diye
  malzeme `../../dokular/orhun_*.png`'ye göreli URI ile bağlı; glb taşınırken `dokular/` aynı göreli düzenle
  taşınmalı. Tek malzeme `M_Orkhon_Tas`: pürüzlülük sabit 0,92, metal 0, tek yüzlü.
- **FBX:** Blender dışa aktarıcısının motor-bağımsız varsayılanı (**-Z ileri, Y yukarı**, `FBX_SCALE_NONE`, yüz
  düzgünleştirme `FACE`), dokular göreli yolla.
- **Çarpışma:** `UCX_<ad>_00` (KT ve BK taşında gövde `_00` + taç `_01`), dışbükey kabuk; **yalnız `.blend` ve FBX'te**
  (glb'de yok). Unreal FBX içe aktarımı `UCX_` önekini doğrudan çarpışma olarak tanır.
- **Görünüm:** düz gölgeleme (flat), her yüz kendi düzlemsel UV adası, adalar örtüşmez; gövdenin dikey kenarları ve
  taç hattı 2-2,6 cm pahlı.

## Toplu önizlemeler (`onizleme/`)

`01-on`, `02-arka`, `03-yan`, `04-uc-ceyrek`, `05-atli-goz` (göz yüksekliği 2,5 m, ~16 m uzaktan),
`06-yakin-yazit` (KT doğu yüzü, ~0,8 m genişlik), `07-kaplumbaga`. Yanlarında 1,80 m low-poly insan ölçüsü.

| | |
|---|---|
| ![önden](onizleme/01-on.jpg) | ![atlı göz hizası](onizleme/05-atli-goz.jpg) |
| ![yakın yazıt](onizleme/06-yakin-yazit.jpg) | ![kaplumbağa kaide](onizleme/07-kaplumbaga.jpg) |

## Yorumlar ve DOĞRULANMAMIŞ seçimler

- **Glif yönü:** satırlar yukarıdan aşağı okunur; Eski Türk yazısı sağdan sola yazılır ve Unicode mantıksal
  sıradadır. Bu iki bilgiyle tutarlı tek döndürme saat yönü tersine 90°'dir: satırın ilk harfi sütunun tepesinde,
  harflerin üstü sola bakar (sütun 90° saat yönünde çevrilince yatay sağdan sola satır olur). Akademik bir baskıyla
  doğrulanmadı (araştırma notu §3.2).
- **Sütun sırası:** KT ve BK'de sağdan sola (popüler kaynaklar, Çince düzenle aynı); Tonyukuk'ta soldan sağa
  (en.wikipedia / Cambridge BSOAS özeti, Ross 1930). DOĞRULANMAMIŞ.
- **Yüz atamaları:** KT/BK doğu = ana yüz, belgu "2nd side" = kuzey, "1st/3rd side" = güney (not §3'teki çıkarım).
  Tonyukuk: W/S/E/N = 7/10/7/11 (I) ve 9/6/8/4 (II); satır sayısından batı/doğu dar yüz kabul edildi.
- **Sütunlar:** her yüzde kaynağın numaralı satırı kadar sütun (KT doğu 40, kuzey 14, güney 14; BK doğu 41,
  güney 17, kuzey 15). Kaynağın başıboş etiketleri (KT-N48x, BK-S?47T, BK-N?74T) kullanılmadı. Harf boyu yüz başına
  satırların ortanca sığma ölçeğiyle sınırlı (~2 cm, kaynaktaki 1,5-2 cm harf boyuyla uyumlu); uzun satır sığacak
  kadar küçülür, metni biten ya da kaynakta Unicode'u olmayan sütunun kalanı **silik oluk** olur. `·` (okunamayan
  harf) ve `…` (boşluk) sığ aşınmış çukur olarak işlenir; hiçbir harf uydurulmadı, metin tekrar edilmedi.
  Tonyukuk verisindeki Yenisey ÖK (U+10C1D) not §4.1'e göre Orhon ÖK'e (U+10C1C) normalleştirildi.
- **KT batı yüzü:** Chen Lu 1916 kopyasının Çince metni (zh.wikipedia), modern noktalama atılarak 416 karakter,
  14 sütun, sağdan sola, sütun başına eşit bölünmüş (taştaki gerçek sütun kırılımları bilinmiyor); `□` silik çukur.
  En solda KT-W-edge-1 Türkçe ek satırı (konumu DOĞRULANMAMIŞ). Taç kartuşu boş bırakıldı: mühür yazısı başlığın
  karakterleri kaynaklarda yok.
- **BK batı yüzü:** Çince metnin hiçbir karakteri kaynaklarda bulunamadı; **karakter uydurulmadı**. Yüz, 14 düzenli,
  okunmaz silik sütun oluğu olarak işlendi; solunda kaynakta olan 7 Türkçe batı satırı (BK-W-edge) yer alır.
- **Tamga:** ölçülmüş çizim yok. Araştırma notu §3.3'e göre KT'nin taç kartuşunda dağ keçisi (arkar) tamgası, BK'nin
  tacının ortasında dağ keçisi resmi var; notun "güvenli model"i profilden dağ keçisidir (geriye kıvrık boynuz, dört
  bacak, kısa kuyruk). İkisi de commons "Ashina_Tribe_Tamga.svg" (CC0, Sebirkhan) betimindeki Aşina düzenine göre
  (baş sol üstte, orak boynuz gövdenin üstüne geriye) stilize profil keçi olarak çizildi, harf benzeri çizgi değil.
  KT: uzun gövde, ayakta, geniş orak boynuz. BK: kendi varyantı, kısa toplu gövde, sıçrayan bacaklar, daha yüksek
  yarım daire boynuz. İkisi de doğu yüzü taç kartuşunda, oyma. Zuev'in çizgi tamgası (commons "Tamga_of_Ashina.png")
  ilk sürümde BK'de denendi, önizlemede Kiril "Я" gibi okunduğu için bırakıldı. Tonyukuk I'in batı yüzündeki boy
  tamgası şekli bilinmediği için çizilmedi.
- **Taç ejderleri:** kaynak "karşılıklı iki ejder" (zh.wikipedia) ve BK için "bükülmüş ejder" diyor; sayı/biçim
  ölçülmemiş. KT: tepede kuyrukları buluşan, başları kartuşa bakan karşılıklı çift (geniş, basık taç). BK: yanlardan
  yükselip tepede çaprazlanan çift (sivri, yüksek taç). Her geniş yüzde bir çift, alçak kabartma geometri + doku
  pulları/gözleri. TDV'nin "kurt emziren çocuk" kabartması (not §7.3) uygulanmadı.
- **Taç yüksekliği:** hiçbir kaynakta sayı yok; KT 0,685, BK 0,90 m tasarım kestirimi. Taç gövdeyle tek blok.
- **Kaplumbağa:** özgün başlar kayıp; baş bütün olarak modellendi. Baş batıya, yani Çince yüz tarafına bakar
  (kazıcıların "türbeye bakar" ifadesinden çıkarım). Kabuk deseni (altıgen pul + kenar pulları), ayaklar, kuyruk,
  eyer ve yuva kaynakta tarif edilmiyor: Çin kaplumbağa kaidesi (龜趺) varsayılanı. Kaide eni (1,33) taşın enine
  (1,32) neredeyse eşit olduğu için taş eyerden ~4 cm taşar.
- **Taş rengi:** kaynaklar çelişiyor (mavi mermer / boz granit / diyorit; Tonyukuk II kırmızı kumtaşı / gri
  granit). Her taş kendi tonunda, hepsi ılık gri / bej / kum / soluk kahve aralığında: KT ılık gri, BK belirgin
  ılık kahve-bej, Tonyukuk I açık kum-bej, Tonyukuk II kızılımsı kum (kumtaşı okuması); kaideler taşlarından biraz
  açık (`TAS` tablosu, `betikler/orhun_anitlar.py`). Önizlemeler `Standard` görünüm dönüşümüyle çekilir
  (albedo olduğu gibi; AgX taşı beyaza yakın soldurdu).
- **Doku çözünürlüğü:** 2048 atlasta KT doğu yazıtı ~470 px/m, harf ~9 px; at üstünden sütun dokusu, yakın planda
  oyma rün okunur ama tek tek harf okunurluğu atlasla sınırlı (`ATLAS = 4096` iki katına çıkarır, dosya 4 kat).

(Araştırma notu oyun reposunun oturum araştırmasıdır, bu repoda yer almaz; § atıfları o nota aittir.)

## Tarihsel kaynaklar

- belgu.org Turik Bitig (TBYK I/1, Bazylkhan 2005): https://belgu.org/en/f/tb-8/ (KT),
  https://belgu.org/en/f/tb-10/ (BK), https://belgu.org/en/f/tb-12/ (Tonyukuk) — ölçüler ve tüm Unicode satırlar.
- Durmuş (ayk.gov.tr PDF; Jisl 1963, Sertkaya 1995): KT 1,22/1,32 en, 44-46 cm, kaplumbağa 2,25 m, mil ile bağlantı.
- Çek tezi: https://dspace.cuni.cz/bitstream/handle/20.500.11956/72956/140036093.pdf — kaplumbağanın batıya bakışı,
  ejder yanındaki dağ keçisi tamgası.
- TDV İslam Ansiklopedisi: https://islamansiklopedisi.org.tr/orhon-yazitlari — 2,27 m yazılı yükseklik, yüz düzeni.
- zh.wikipedia: https://zh.wikipedia.org/wiki/闕特勤碑 — Çince metin, karşılıklı ejderler.
- tr.wikipedia Tonyukuk Yazıtı, tonyukuk.net, en.wikipedia Orkhon/Tonyukuk inscriptions — satır sayıları, yön.
- commons: Ashina_Tribe_Tamga.svg, Tamga_of_Ashina.png, Kultigin_Monument_of_Orkhon_Inscriptions.jpeg,
  TonyukukInscriptions_(3).jpg.
- Fontlar: Noto Sans Old Turkic, Noto Serif TC (SIL OFL 1.1), notofonts GitHub.

## Lisanslar

- **3D modeller, dokular, önizlemeler ve betikler:** Tüm hakları saklıdır — © toklutimur. (Henüz açık bir lisans
  seçilmedi.)
- **Yazıt metinleri** (`metin/`): 8. yüzyıl metinleri, kamu malı. Unicode dökümler belgu.org Turik Bitig'den,
  Kül Tigin Çince metni zh.wikipedia'dan (Chen Lu 1916 kopyası) alındı.
- **Fontlar** (`font/`): Noto Sans Old Turkic ve Noto Serif TC alt kümesi, SIL Open Font License 1.1
  (`font/OFL.txt`, `font/OFL-NotoSerifTC.txt`). Alt küme OFL'nin izin verdiği türev çalışmadır.

## Nasıl üretildi

Modeller elle değil, Blender 5.3'te arka planda çalışan tek bir deterministik Python betiğiyle
(`betikler/orhun_anitlar.py`) üretildi: kesitlerden loft edilen gövdeler, pahlı kenarlar, düzlemsel UV adaları,
yazıtın Noto Sans Old Turkic glifleriyle atlasa oyulması (renk + normal), dışbükey UCX kabukları ve glb/FBX/.blend
dışa aktarımı. Önizlemeler aynı koşuda `betikler/orhun_onizleme.py` ile EEVEE'de çekildi. Betikler
**Bozkır Okçusu** oyun reposunun düzeninde çalışır (bkz. `betikler/README.md`).

Bu repodaki anıt başına dosyalar ana `.blend`'den yeniden modellenmeden ayrıldı:

```
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python araclar/ayir.py -- <oyun-reposu>/assets_src
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python araclar/onizle.py
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python araclar/dogrula.py
```

`ayir.py` ana dosyayı `blend/`'e yazar, her anıtın koleksiyonunu ayrı `.blend`'e böler, FBX'i o `.blend`'den üretici
betikle aynı ayarlarla yeniden dışa aktarır (yalnız doku yolu yeni düzene göre değişir) ve glb'lerin yalnız doku
URI'sini `../dokular/` → `../../dokular/` olarak düzeltir (geometri baytları aynı kalır). `dogrula.py` her `.blend`,
glb ve FBX'i Blender'da açıp nesne adlarını, dokuların yüklendiğini ve üçgen sayılarını denetler.
