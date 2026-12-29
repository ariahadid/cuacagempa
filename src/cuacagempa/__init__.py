"""Klien Python tidak resmi untuk Data Terbuka BMKG: gempa bumi dan prakiraan cuaca."""

from .client import BMKG
from .errors import (
    BatasAksesError,
    CuacaGempaError,
    HTTPError,
    KoneksiError,
    ResponsTidakValidError,
    WilayahTidakDitemukanError,
)
from .models import Dirasakan, Gempa, Lokasi, Prakiraan, PrakiraanCuaca

__version__ = "0.1.0"

ATRIBUSI = "Sumber: BMKG"
"""Wajib ditampilkan di aplikasi yang memakai data ini, sesuai ketentuan BMKG."""

__all__ = [
    "ATRIBUSI",
    "BMKG",
    "BatasAksesError",
    "CuacaGempaError",
    "Dirasakan",
    "Gempa",
    "HTTPError",
    "KoneksiError",
    "Lokasi",
    "Prakiraan",
    "PrakiraanCuaca",
    "ResponsTidakValidError",
    "WilayahTidakDitemukanError",
]
