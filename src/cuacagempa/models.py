"""Model data. Semua waktu memiliki zona waktu (timezone-aware)."""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from typing import Any
from urllib.parse import quote

from .errors import ResponsTidakValidError

URL_SHAKEMAP = "https://cdn.bmkg.go.id/"
WIB = timezone(timedelta(hours=7), "WIB")

_ROMAWI = {
    teks: angka
    for angka, teks in enumerate(
        ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"), start=1
    )
}
_POLA_MMI = re.compile(r"^([IVX]+)(?:\s*-\s*([IVX]+))?\s+(.+)$")


@dataclass(frozen=True, slots=True)
class Dirasakan:
    """Satu wilayah yang merasakan gempa, dalam skala MMI (1-12)."""

    wilayah: str
    mmi_min: int | None
    mmi_maks: int | None


@dataclass(frozen=True, slots=True)
class Gempa:
    """Satu kejadian gempa bumi."""

    waktu: datetime
    """Waktu kejadian dalam UTC."""
    magnitudo: float
    kedalaman_km: float
    lintang: float
    """Negatif berarti Lintang Selatan."""
    bujur: float
    wilayah: str
    potensi: str | None
    """Teks asli BMKG tentang potensi tsunami atau status dirasakan."""
    teks_dirasakan: str | None
    """Teks asli BMKG tentang wilayah yang merasakan gempa."""
    url_shakemap: str | None

    @property
    def waktu_wib(self) -> datetime:
        return self.waktu.astimezone(WIB)

    @property
    def berpotensi_tsunami(self) -> bool | None:
        """``True``/``False`` hanya bila BMKG menyatakannya secara jelas.

        ``None`` berarti data ini tidak menyebutkannya, BUKAN berarti aman.
        Selalu baca juga teks asli di :attr:`potensi`.
        """
        teks = " ".join((self.potensi or "").lower().split())
        if re.search(r"\btidak berpotensi tsunami\b", teks):
            return False
        if re.match(r"berpotensi tsunami\b", teks):
            return True
        return None

    @property
    def dirasakan(self) -> tuple[Dirasakan, ...]:
        """Wilayah yang merasakan gempa, sudah diurai dari :attr:`teks_dirasakan`."""
        potongan = (bagian.strip() for bagian in (self.teks_dirasakan or "").split(","))
        return tuple(_urai_dirasakan(bagian) for bagian in potongan if bagian)

    def jarak_km(self, lintang: float, bujur: float) -> float:
        """Jarak permukaan dari episentrum ke sebuah titik (rumus haversine)."""
        phi1, phi2 = math.radians(self.lintang), math.radians(lintang)
        d_phi = phi2 - phi1
        d_lambda = math.radians(bujur - self.bujur)
        a = (
            math.sin(d_phi / 2) ** 2
            + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
        )
        return 2 * 6371.0088 * math.asin(min(1.0, math.sqrt(a)))

    @classmethod
    def dari_bmkg(cls, data: Mapping[str, Any]) -> Gempa:
        try:
            lintang, bujur = (float(nilai) for nilai in data["Coordinates"].split(","))
            shakemap = data.get("Shakemap")
            return cls(
                waktu=_waktu_utc(data["DateTime"]),
                magnitudo=float(data["Magnitude"]),
                kedalaman_km=float(data["Kedalaman"].lower().removesuffix("km").strip()),
                lintang=lintang,
                bujur=bujur,
                wilayah=data["Wilayah"],
                potensi=data.get("Potensi") or None,
                teks_dirasakan=data.get("Dirasakan") or None,
                url_shakemap=URL_SHAKEMAP + quote(shakemap) if shakemap else None,
            )
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            raise ResponsTidakValidError(f"Data gempa tidak dapat dibaca: {e!r}") from e


@dataclass(frozen=True, slots=True)
class Lokasi:
    """Kelurahan atau desa yang diprakirakan."""

    kode: str
    desa: str
    kecamatan: str
    kota_kabupaten: str
    provinsi: str
    lintang: float
    bujur: float


@dataclass(frozen=True, slots=True)
class Prakiraan:
    """Prakiraan cuaca untuk satu waktu."""

    waktu: datetime
    """Waktu dalam UTC."""
    waktu_lokal: datetime
    kode_cuaca: int | None
    cuaca: str | None
    cuaca_en: str | None
    suhu_c: float | None
    kelembapan_persen: float | None
    kecepatan_angin_kmj: float | None
    arah_angin: str | None
    """Arah datangnya angin, misalnya ``SW``."""
    tutupan_awan_persen: float | None
    jarak_pandang: str | None


@dataclass(frozen=True, slots=True)
class PrakiraanCuaca:
    """Prakiraan cuaca satu kelurahan/desa untuk 3 hari ke depan."""

    lokasi: Lokasi
    waktu_analisis: datetime | None
    """Waktu BMKG memproduksi prakiraan ini, dalam UTC."""
    prakiraan: tuple[Prakiraan, ...]

    @classmethod
    def dari_bmkg(cls, data: Mapping[str, Any]) -> PrakiraanCuaca:
        try:
            lok = data["lokasi"]
            mentah = [item for blok in data["data"] for hari in blok["cuaca"] for item in hari]
            analisis = next((m["analysis_date"] for m in mentah if m.get("analysis_date")), None)
            return cls(
                lokasi=Lokasi(
                    kode=lok["adm4"],
                    desa=lok["desa"],
                    kecamatan=lok["kecamatan"],
                    kota_kabupaten=lok["kotkab"],
                    provinsi=lok["provinsi"],
                    lintang=float(lok["lat"]),
                    bujur=float(lok["lon"]),
                ),
                waktu_analisis=_waktu_utc(analisis) if analisis else None,
                prakiraan=tuple(
                    sorted((_urai_prakiraan(m) for m in mentah), key=lambda p: p.waktu)
                ),
            )
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            raise ResponsTidakValidError(f"Data prakiraan tidak dapat dibaca: {e!r}") from e


def _waktu_utc(teks: str) -> datetime:
    waktu = datetime.fromisoformat(teks)
    return waktu.replace(tzinfo=UTC) if waktu.tzinfo is None else waktu.astimezone(UTC)


def _urai_dirasakan(teks: str) -> Dirasakan:
    cocok = _POLA_MMI.match(teks)
    if cocok:
        bawah, atas, wilayah = cocok.groups()
        minimum, maksimum = _ROMAWI.get(bawah), _ROMAWI.get(atas or bawah)
        if minimum is not None and maksimum is not None:
            return Dirasakan(wilayah, minimum, maksimum)
    return Dirasakan(teks, None, None)


def _angka(nilai: Any) -> float | None:
    return None if nilai is None else float(nilai)


def _urai_prakiraan(data: Mapping[str, Any]) -> Prakiraan:
    waktu = _waktu_utc(data["utc_datetime"])
    lokal = datetime.fromisoformat(data["local_datetime"])
    # Selisih kedua waktu memberi zona waktu setempat (WIB/WITA/WIT).
    zona = timezone(lokal - waktu.replace(tzinfo=None))
    kode = data.get("weather")
    return Prakiraan(
        waktu=waktu,
        waktu_lokal=lokal.replace(tzinfo=zona),
        kode_cuaca=None if kode is None else int(kode),
        cuaca=data.get("weather_desc"),
        cuaca_en=data.get("weather_desc_en"),
        suhu_c=_angka(data.get("t")),
        kelembapan_persen=_angka(data.get("hu")),
        kecepatan_angin_kmj=_angka(data.get("ws")),
        arah_angin=data.get("wd"),
        tutupan_awan_persen=_angka(data.get("tcc")),
        jarak_pandang=data.get("vs_text"),
    )
