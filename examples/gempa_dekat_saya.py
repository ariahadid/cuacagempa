"""Tampilkan gempa dirasakan dalam radius tertentu dari lokasimu."""

from cuacagempa import ATRIBUSI, BMKG

LINTANG, BUJUR = -6.9175, 107.6191  # Bandung
RADIUS_KM = 200

for gempa in BMKG().gempa_dirasakan():
    jarak = gempa.jarak_km(LINTANG, BUJUR)
    if jarak <= RADIUS_KM:
        print(f"{gempa.waktu_wib:%d-%m-%Y %H:%M} WIB | M {gempa.magnitudo} | {jarak:.0f} km")
        print(f"  {gempa.wilayah}")

print(ATRIBUSI)
