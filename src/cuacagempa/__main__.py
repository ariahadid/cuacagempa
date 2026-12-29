"""Perintah terminal: ``cuacagempa gempa`` dan ``cuacagempa cuaca KODE``."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from datetime import datetime
from typing import Any

from . import ATRIBUSI, BMKG, CuacaGempaError, Gempa, PrakiraanCuaca, __version__


def _json(data: Any) -> str:
    def ubah(nilai: Any) -> str:
        if isinstance(nilai, datetime):
            return nilai.isoformat()
        raise TypeError(type(nilai).__name__)

    return json.dumps(
        {"atribusi": ATRIBUSI, "data": data}, default=ubah, ensure_ascii=False, indent=2
    )


def _teks_gempa(gempa: Gempa) -> str:
    baris = [
        f"M {gempa.magnitudo:.1f} | {gempa.waktu_wib:%d-%m-%Y %H:%M:%S} WIB | "
        f"kedalaman {gempa.kedalaman_km:g} km",
        f"  {gempa.wilayah}",
    ]
    if gempa.potensi:
        baris.append(f"  {gempa.potensi}")
    if gempa.teks_dirasakan:
        baris.append(f"  Dirasakan (MMI): {gempa.teks_dirasakan}")
    return "\n".join(baris)


def _teks_cuaca(hasil: PrakiraanCuaca) -> str:
    lok = hasil.lokasi
    baris = [f"{lok.desa}, {lok.kecamatan}, {lok.kota_kabupaten}, {lok.provinsi}"]
    for p in hasil.prakiraan:
        suhu = "-" if p.suhu_c is None else f"{p.suhu_c:g}°C"
        lembap = "-" if p.kelembapan_persen is None else f"{p.kelembapan_persen:g}%"
        baris.append(f"  {p.waktu_lokal:%d-%m %H:%M}  {suhu:>5}  {lembap:>4}  {p.cuaca or '-'}")
    return "\n".join(baris)


def main(argv: Sequence[str] | None = None, klien: BMKG | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cuacagempa", description="Data Terbuka BMKG dari terminal (tidak resmi)."
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="perintah", required=True)

    p_gempa = sub.add_parser("gempa", help="info gempa bumi")
    p_gempa.add_argument(
        "jenis", nargs="?", choices=("terbaru", "m5", "dirasakan"), default="terbaru"
    )
    p_gempa.add_argument("--json", action="store_true", help="keluaran JSON")

    p_cuaca = sub.add_parser("cuaca", help="prakiraan cuaca 3 hari")
    p_cuaca.add_argument("kode", help="kode kelurahan/desa, misalnya 31.71.03.1001")
    p_cuaca.add_argument("--json", action="store_true", help="keluaran JSON")

    args = parser.parse_args(argv)
    bmkg = klien or BMKG()
    try:
        if args.perintah == "gempa":
            if args.jenis == "terbaru":
                daftar = [bmkg.gempa_terbaru()]
            elif args.jenis == "m5":
                daftar = bmkg.gempa_m5()
            else:
                daftar = bmkg.gempa_dirasakan()
            data: Any = [asdict(g) for g in daftar]
            teks = "\n\n".join(_teks_gempa(g) for g in daftar)
        else:
            hasil = bmkg.prakiraan_cuaca(args.kode)
            data, teks = asdict(hasil), _teks_cuaca(hasil)
    except (CuacaGempaError, ValueError) as e:
        print(f"Kesalahan: {e}", file=sys.stderr)
        return 1

    print(_json(data) if args.json else f"{teks}\n\n{ATRIBUSI}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
