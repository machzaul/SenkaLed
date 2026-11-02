#!/usr/bin/env python3
"""
wifi_manager.py
Modul pengelola koneksi Wi-Fi otomatis untuk Raspberry Pi (Debian Bookworm/Bullseye).
Fitur Multi-Profile Failover:
1. Prioritas Utama  : Modem 4G (SSID: 4G-WiFi6-2764, Pass: 1234567890)
2. Prioritas Cadangan: Hotspot HP (SSID: senka, Pass: 12345678)
Otomatis beralih (failover) jika modem mati/tidak terdeteksi,
dan auto-reconnect berkala jika koneksi terputus.
"""

import subprocess
import time
import threading

# Daftar Profil Wi-Fi terdaftar berurutan prioritas
WIFI_PROFILES = [
    {
        "name": "MODEM_4G",
        "ssid": "4G-WiFi6-2764",
        "psk": "1234567890",
        "priority": 100
    },
    {
        "name": "HOTSPOT_HP_CADANGAN",
        "ssid": "senka",
        "psk": "12345678",
        "priority": 90
    }
]


def check_internet():
    """Memeriksa apakah Raspberry Pi memiliki akses internet riil."""
    try:
        res = subprocess.run(
            ["ping", "-c", "1", "-W", "2", "8.8.8.8"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        return res.returncode == 0
    except Exception:
        return False


def get_current_wifi_ssid():
    """Mendapatkan nama SSID yang sedang terhubung saat ini."""
    # 1. Coba lewat nmcli
    try:
        res = subprocess.run(
            ["nmcli", "-t", "-f", "active,ssid", "dev", "wifi"],
            capture_output=True,
            text=True,
            timeout=3
        )
        if res.returncode == 0:
            for line in res.stdout.strip().split("\n"):
                if line.startswith("yes:"):
                    return line.split(":", 1)[1]
    except Exception:
        pass

    # 2. Coba lewat iwgetid
    try:
        res = subprocess.run(["iwgetid", "-r"], capture_output=True, text=True, timeout=3)
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    except Exception:
        pass

    return None


def get_available_ssids():
    """Memindai SSID Wi-Fi yang sedang mengudara (terdeteksi) di sekitar Raspberry Pi."""
    found = set()
    try:
        res = subprocess.run(
            ["nmcli", "-t", "-f", "SSID", "dev", "wifi", "list"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if res.returncode == 0:
            for line in res.stdout.strip().split("\n"):
                s = line.strip()
                if s:
                    found.add(s)
    except Exception:
        pass
    return found


def connect_to_ssid(ssid, psk):
    """Menghubungkan ke SSID tertentu via nmcli."""
    print(f"[WiFiManager] Mencoba menghubungkan ke Wi-Fi: '{ssid}'...")
    try:
        cmd = ["nmcli", "dev", "wifi", "connect", ssid, "password", psk]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        if res.returncode == 0:
            print(f"[WiFiManager] Berhasil terhubung ke '{ssid}'.")
            return True
        else:
            msg = res.stderr.strip() or res.stdout.strip()
            if "already active" in msg.lower() or "activated" in msg.lower():
                print(f"[WiFiManager] Koneksi '{ssid}' sudah aktif.")
                return True
            print(f"[WiFiManager] info nmcli: {msg}")
    except Exception as e:
        print(f"[WiFiManager] error nmcli: {e}")
    return False


def smart_wifi_connect():
    """
    Mencari Wi-Fi yang tersedia sesuai urutan prioritas:
    1. Cek apakah Modem 4G (4G-WiFi6-2764) tersedia -> Jika ya, hubungkan.
    2. Jika tidak ada, cek Hotspot HP (senka) -> Hubungkan.
    """
    current = get_current_wifi_ssid()
    known_ssids = [p["ssid"] for p in WIFI_PROFILES]

    # Jika sudah tersambung ke salah satu dan internet aktif, tidak perlu ganti
    if current in known_ssids and check_internet():
        return True

    available = get_available_ssids()
    print(f"[WiFiManager] SSID terdeteksi di sekitar: {list(available) if available else 'Memindai...'}")

    # Iterasi sesuai urutan prioritas profil
    for profile in WIFI_PROFILES:
        target_ssid = profile["ssid"]
        target_psk = profile["psk"]

        # Jika SSID terdeteksi di udara (atau jika daftar scan kosong, kita coba paksa sambung)
        if not available or target_ssid in available:
            print(f"[WiFiManager] Target ditemukan: '{target_ssid}' ({profile['name']}).")
            if connect_to_ssid(target_ssid, target_psk):
                # Verifikasi internet setelah connect
                time.sleep(2)
                if check_internet():
                    print(f"[WiFiManager][ONLINE] Tersambung ke '{target_ssid}' dengan akses internet!")
                    return True
                else:
                    print(f"[WiFiManager][WARNING] Tersambung ke '{target_ssid}' namun belum ada koneksi internet.")
                    return True

    print("[WiFiManager][OFFLINE] Tidak ada profil Wi-Fi (Modem/Hotspot) yang dapat dihubungi saat ini.")
    return False


def start_wifi_watchdog(check_interval=15):
    """
    Menjalankan background thread pemantau Wi-Fi otomatis.
    Secara berkala memverifikasi koneksi. Jika internet mati atau Wi-Fi lepas,
    akan otomatis mencoba modem utama lalu fallback ke hotspot 'senka'.
    """
    def watchdog_worker():
        print("[WiFiManager] Watchdog Multi-Profile aktif (Modem 4G & Hotspot 'senka').")
        # Coba sambungkan saat awal boot
        time.sleep(2)
        smart_wifi_connect()

        while True:
            time.sleep(check_interval)
            current = get_current_wifi_ssid()
            has_internet = check_internet()
            known_ssids = [p["ssid"] for p in WIFI_PROFILES]

            # Jika Wi-Fi lepas atau tidak ada internet
            if current not in known_ssids or not has_internet:
                print(f"[WiFiManager][WATCHDOG] Koneksi internet putus / Wi-Fi lepas (Current: {current}). Memulai failover...")
                smart_wifi_connect()

    thread = threading.Thread(target=watchdog_worker, daemon=True)
    thread.start()
    return thread


if __name__ == "__main__":
    print(f"Current Wi-Fi: {get_current_wifi_ssid()}")
    print(f"Internet OK: {check_internet()}")
    smart_wifi_connect()
