# cuacagempa

Klien Python **tidak resmi** untuk [Data Terbuka BMKG](https://www.bmkg.go.id/data): gempa bumi terkini dan prakiraan cuaca sampai tingkat kelurahan/desa.

*[English version below](#english)*

- Tanpa dependensi tambahan
- Tipe data lengkap, semua waktu punya zona waktu
- Cache dan pembatas akses bawaan, mengikuti batas BMKG (60 permintaan per menit per IP)
- Bisa dipakai dari Python atau terminal

> [!WARNING]
> Jangan jadikan library ini satu-satunya sumber peringatan bencana. Ikuti selalu kanal resmi BMKG.

## Instalasi

Butuh Python 3.11 ke atas.

```bash
pip install git+https://github.com/ariahadid/cuacagempa
```

## Pemakaian

```python
from cuacagempa import ATRIBUSI, BMKG

bmkg = BMKG()

gempa = bmkg.gempa_terbaru()
print(gempa.magnitudo, gempa.wilayah, gempa.waktu_wib)
print(f"{gempa.jarak_km(-6.9175, 107.6191):.0f} km dari Bandung")

for wilayah in gempa.dirasakan:
    print(wilayah.wilayah, wilayah.mmi_min, wilayah.mmi_maks)

cuaca = bmkg.prakiraan_cuaca("31.71.03.1001")  # Kelurahan Kemayoran
for p in cuaca.prakiraan:
    print(p.waktu_lokal, p.suhu_c, p.cuaca)

print(ATRIBUSI)  # wajib ditampilkan
```

| Fungsi | Hasil |
|---|---|
| `gempa_terbaru()` | Satu gempa terbaru |
| `gempa_m5()` | 15 gempa terakhir M 5,0+ |
| `gempa_dirasakan()` | 15 gempa terakhir yang dirasakan |
| `prakiraan_cuaca(kode)` | Prakiraan 3 hari untuk satu kelurahan/desa |

`kode` adalah kode wilayah Kemendagri tingkat IV (kelurahan/desa).

**Tentang `gempa.berpotensi_tsunami`:** nilainya `True` atau `False` hanya bila BMKG menyatakannya secara jelas. `None` berarti tidak disebutkan, **bukan** berarti aman. Teks aslinya ada di `gempa.potensi`.

Semua kesalahan library adalah turunan `CuacaGempaError`. Format kode wilayah yang salah memunculkan `ValueError`.

### Terminal

```bash
cuacagempa gempa              # gempa terbaru
cuacagempa gempa dirasakan
cuacagempa cuaca 31.71.03.1001
cuacagempa gempa m5 --json
```

## Ketentuan data BMKG

Lisensi MIT hanya berlaku untuk kode ini, bukan untuk datanya. Data mengikuti [Ketentuan Penggunaan BMKG](https://www.bmkg.go.id/ketentuan-penggunaan). Antara lain:

- Cantumkan "Sumber: BMKG".
- Jangan mengubah makna informasi aslinya.
- Hak pakainya untuk keperluan pribadi dan nonkomersial.
- Poin 9.3 mewajibkan izin tertulis BMKG untuk "pengemasan ulang, integrasi ke aplikasi pihak ketiga, atau penggunaan data untuk tujuan komersial".

Baca ketentuan lengkapnya dan tanyakan ke BMKG bila ragu sebelum merilis aplikasi. Pembatas akses berlaku per objek `BMKG`, jadi pakai satu objek bersama di aplikasimu.

## Kontribusi

Lihat [CONTRIBUTING.md](CONTRIBUTING.md) dan ide pekerjaan di [ROADMAP.md](ROADMAP.md).

---

## English

An **unofficial** Python client for [BMKG Open Data](https://www.bmkg.go.id/en/data/gempabumi), Indonesia's meteorology and geophysics agency. It covers recent earthquakes and 3-day weather forecasts down to village level. No dependencies, fully typed, with built-in caching and rate limiting. Requires Python 3.11+.

```python
from cuacagempa import BMKG

bmkg = BMKG()
quake = bmkg.gempa_terbaru()  # latest earthquake
strong = bmkg.gempa_m5()  # last 15 of M 5.0+
felt = bmkg.gempa_dirasakan()  # last 15 felt by people
forecast = bmkg.prakiraan_cuaca("31.71.03.1001")  # by level-IV region code
print(quake.magnitudo, quake.waktu, forecast.prakiraan[0].cuaca_en)
```

`berpotensi_tsunami` (tsunami potential) is `None` when BMKG does not state it, which does **not** mean it is safe. Do not rely on this library as your only source of disaster warnings.

The MIT license covers this code only. The data is subject to [BMKG's terms](https://www.bmkg.go.id/ketentuan-penggunaan): credit "Sumber: BMKG", and get BMKG's written permission for commercial use. Section 9.3 also mentions repackaging and third-party app integration, so check with BMKG before releasing an app.
