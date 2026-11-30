# Gakumas ID — Paket Rilis v1

Terjemahan Indonesia buat **Gakumas** (Gakuen iDOLM@STER), dari paket bahasa Inggris.
Dibuat 30 Nov 2026.
Sumber: paket bahasa Inggris dari `NatsumeLS/Gakumas-Translation-Data-EN`, rilis `20261126.102613.main.6064507` (26 Nov 2026).

## Isi paket

Semua hasil ada di folder `local-files/` dengan struktur dan nama file **identik** dengan paket aslinya:

| Folder / file | Jumlah | String |
|---|---|---|
| `localization.json` | 1 file | 7.393 key |
| `generic.json` | 1 file | 525 key |
| `genericTrans/index/` | 22 file | teks index |
| `genericTrans/lyrics/` | 65 file | 1.948 baris lirik |
| `masterTrans/` | 113 file | 1.685.756 leaf data |
| `resource/` | 3.692 file | dialog `adv_*` (text/title/choice text) |

Total 3.894 berkas, ±489 MB tidak terkompresi.

## Gaya terjemahan

- Dialog & UI pakai bahasa sehari-hari yang santai. Istilah game tetap Inggris.
- Lirik: gaya puitis subtitle OP/ED, **tanpa** slang.
- Nama karakter, judul lagu, nama unit, label universal (OK/SSR/SR/Lv/Max) tidak diterjemahkan.
- Tag & placeholder (`<nobr>`, `<color=…>`, `{0}`, `%s`, `\n`, atribut `clip=`/`name=`/`se=`/…) dipertahankan persis.

## Cara pakai

### Manual

1. Backup folder `local-files` milik game/paket asli.
2. Salin isi `local-files/` dari paket ini menimpa folder `local-files` yang lama.
3. Jalankan game seperti biasa.

### Lewat Localify

1. Di Localify, buka **Resource Settings**.
2. Ganti **API Address** dengan `https://api.github.com/repos/munirlv1/Gakumas-Translation-Data-ID/releases/latest`, lalu tap **Check** — Localify akan mendeteksi versi dan mengunduh zip-nya.
3. Alternatif: aktifkan **Use Remote ZIP Resource** lalu isi link langsung ke file zip rilis ini.

## Verifikasi yang sudah dilakukan

- Struktur 1:1 dengan paket EN: 0 key/berkas hilang, 0 urutan key berubah.
- 0 tag/placeholder rusak; 0 selisih jumlah baris dialog; 0 selisih jumlah escape `\n`.
- Atribut dialog (`clip=`, `name=`, `se=`, `voice=`, `choices=`, `char=`) identik dengan sumber: 0 selisih.
- 0 sisa teks Inggris (selain judul lagu, nama tier ranking, istilah wajib, dan teks lisensi).

## Catatan

- Paket sumber EN tidak diubah sama sekali (3.895 berkas identik sha256 dengan arsip aslinya).
