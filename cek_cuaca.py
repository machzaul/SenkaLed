#!/usr/bin/env python3
"""
cek_cuaca.py
Script cepat & mandiri untuk melihat data update nilai API Cuaca & UV
secara langsung untuk lokasi BLOK M dan CFD SUDIRMAN tanpa perlu menyalakan LED.
"""

import requests
import time

LOCATIONS = {
    "BLOK M": {
        "lat": -6.244342,
        "lon": 106.799238,
        "area": "Kawasan Blok M, Jakarta Selatan"
    },
    "CFD SUDIRMAN": {
        "lat": -6.224413,
        "lon": 106.803868,
        "area": "Koridor FX Sudirman / GBK / Senayan"
    }
}


def get_uv_level(uv_value):
    if uv_value < 3.0:
        return "LOW"
    elif uv_value < 6.0:
        return "MED"
    elif uv_value < 11.0:
        return "HIGH"
    else:
        return "EXT"


def cek_data_api():
    print("=" * 65)
    print("   MONITORING UPDATE NILAI API OPEN-METEO (JAKARTA REAL-TIME)   ")
    print("=" * 65)

    for name, info in LOCATIONS.items():
        lat = info["lat"]
        lon = info["lon"]
        url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={lat}&longitude={lon}&"
            f"current=temperature_2m,uv_index&timezone=Asia%2FJakarta"
        )

        try:
            res = requests.get(url, timeout=10)
            if res.status_code == 200:
                data = res.json()
                curr = data.get("current", {})
                waktu = curr.get("time", "-")
                temp_raw = curr.get("temperature_2m", 0.0)
                uv_raw = curr.get("uv_index", 0.0)

                temp_bulat = int(round(temp_raw))
                uv_bulat = int(round(uv_raw))
                level = get_uv_level(uv_raw)

                print(f"\n[+] LOKASI: {name}")
                print(f"    Wilayah       : {info['area']}")
                print(f"    Koordinat     : {lat}, {lon}")
                print(f"    Waktu Update  : {waktu} WIB")
                print(f"    Data Asli API : Suhu = {temp_raw} °C | UV Index = {uv_raw}")
                print(f"    Tampilan LED  : TEMP = {temp_bulat}°C | UV IDX = {uv_bulat} | UV LVL = {level}")
            else:
                print(f"\n[-] {name}: Gagal mengambil data (HTTP Status: {res.status_code})")
        except Exception as e:
            print(f"\n[-] {name}: Error koneksi internet -> {e}")

    print("\n" + "=" * 65)


if __name__ == "__main__":
    cek_data_api()
