# Üretici betikler (oyun reposundan kopya)

Bu klasördeki dosyalar, anıtları üreten **Bozkır Okçusu** oyun reposunun `main` dalından (commit `42dfa16`)
olduğu gibi kopyalandı; yeniden düzenlenmedi. Hepsi **oyun reposunun düzeninde** çalışacak biçimde yazılmıştır:
repo kökünü kendi konumlarından (`tools/blender/` ya da `tools/orhun/`, iki klasör yukarı) bulur ve
`assets_src/orhun/...`, `assets_src/blender/orhun-anitlar.blend` yollarına yazar. Bu repoda doğrudan
çalıştırılırsa yanlış yere yazar ya da kaynak bulamaz; kayıt ve inceleme için buradadır.

| Dosya | Oyun reposundaki yeri | Ne yapar |
|---|---|---|
| `orhun_anitlar.py` | `tools/blender/` | Geometri, UV, 2048² atlas (renk + normal), UCX kabukları, glb/FBX/.blend dışa aktarımı (Blender 5.3, arka plan) |
| `orhun_onizleme.py` | `tools/blender/` | `orhun_anitlar.py` sonunda çağrılan önizleme sahnesi ve 7 çekim (sahne .blend'e kaydedilmez) |
| `metin-cikar.mjs` | `tools/orhun/` | Araştırma notundan `metin/*.json` yazıt verisini çıkarır (not repoda değil) |
| `cince-altkume.py` | `tools/orhun/` | Noto Serif TC'den Kül Tigin Çince metninin alt küme fontunu çıkarır (fontTools) |

Bu repoya ait, bu repo düzeninde çalışan araçlar `../araclar/` altındadır.
