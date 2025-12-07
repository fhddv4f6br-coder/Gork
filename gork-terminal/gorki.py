#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
gorki.py – Dein persönlicher GORK-Datei-Index mit niedlichem Dino-Freund
"""

import os
import time
import sqlite3
import hashlib
from pathlib import Path

# ================== KONFIGURATION ==================

# Hier den Ordner eintragen, den du indexieren willst
#WORK_DIR = Path.home() / "TEST_GORK"                  # ← funktioniert sofort
WORK_DIR = Path.home() / "/home/duti/Schreibtisch/gork-projekt/gork-terminal"
# WORK_DIR = Path("/home/duti/Zeichnen/Photoshop projects 2/Photoshop projects")  # später

DB_PATH = Path("gork_index.sqlite3")

HASH_BITS = 256


# ================== HILFSFUNKTIONEN ==================

def hash_path_to_bits(path: Path, bits: int = HASH_BITS) -> str:
    h = hashlib.sha256(str(path).encode("utf-8")).digest()
    bitstring = "".join(f"{b:08b}" for b in h)
    return bitstring[:bits]


def init_db(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path TEXT UNIQUE NOT NULL,
            bit_hash TEXT NOT NULL,
            size INTEGER NOT NULL,
            mtime REAL NOT NULL,
            ext TEXT NOT NULL,
            is_psd INTEGER NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def rebuild_index(work_dir: Path, conn: sqlite3.Connection) -> None:
    if not work_dir.exists():
        print(f"Fehler: WORK_DIR existiert nicht: {work_dir}")
        print("   Bitte oben im Skript WORK_DIR richtig setzen!")
        return

    print(f"Baue Index neu auf für: {work_dir}")
    print("  Das kann bei vielen Dateien ein paar Sekunden/Minuten dauern … 🦖")

    start_time = time.time()
    conn.execute("DELETE FROM files")
    conn.commit()

    total_files = 0
    for root, _, files in os.walk(work_dir):
        root_path = Path(root)
        for name in files:
            file_path = root_path / name
            try:
                st = file_path.stat()
            except (FileNotFoundError, PermissionError):
                continue

            total_files += 1
            bit_hash = hash_path_to_bits(file_path)
            ext = file_path.suffix.lower()
            is_psd = 1 if ext == ".psd" else 0

            conn.execute(
                """
                INSERT OR REPLACE INTO files 
                (path, bit_hash, size, mtime, ext, is_psd)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (str(file_path), bit_hash, st.st_size, st.st_mtime, ext, is_psd),
            )

            if total_files % 500 == 0:
                print(f"   … {total_files} Dateien indexiert …")

    conn.commit()
    duration = time.time() - start_time
    print(f"\nFertig! {total_files} Dateien in {duration:.1f} Sekunden indexiert 💚")
    print(f"Datenbank gespeichert unter: {DB_PATH.resolve()}\n")


def search_by_name(conn: sqlite3.Connection, pattern: str, limit: int = 30) -> None:
    print(f"\nSuche nach „{pattern}“ (max. {limit} Treffer):")
    cursor = conn.execute(
        """
        SELECT path, size, mtime, ext
        FROM files
        WHERE LOWER(path) LIKE LOWER(?)
        ORDER BY path
        LIMIT ?
        """,
        (f"%{pattern}%", limit),
    )

    results = cursor.fetchall()
    if not results:
        print("   → Keine Treffer 😿")
        return

    for path, size, mtime, ext in results:
        print("─" * 50)
        print(f"Pfad  : {path}")
        print(f"Größe : {size // 1024:,} KB")
        print(f"Geändert: {time.strftime('%Y-%m-%d %H:%M', time.localtime(mtime))}")
        print(f"Typ   : {ext.upper() if ext else 'keine Endung'}")


def list_psd_files(conn: sqlite3.Connection, limit: int = 30) -> None:
    print(f"\nLetzte {limit} PSD-Dateien (nach Änderungsdatum):")
    cursor = conn.execute(
        """
        SELECT path, size, mtime
        FROM files
        WHERE is_psd = 1
        ORDER BY mtime DESC
        LIMIT ?
        """,
        (limit,),
    )

    results = cursor.fetchall()
    if not results:
        print("   → Noch keine PSD-Dateien im Index gefunden 🦖")
        return

    for path, size, mtime in results:
        print("─" * 50)
        print(f"{path}")
        print(f"   → {size // 1024:,} KB – {time.strftime('%Y-%m-%d %H:%M', time.localtime(mtime))}")


def main_menu() -> None:
    print("🦖 Willkommen beim GORK-Index! 🦖")
    print(f"Arbeitsordner: {WORK_DIR}\n")

    conn = init_db(DB_PATH)

    while True:
        print("\nWas möchtest du tun?")
        print("   1 – Index komplett neu aufbauen")
        print("   2 – Nach Dateinamen/Pfad suchen")
        print("   3 – Neueste PSD-Dateien anzeigen")
        print("   4 – Beenden")
        choice = input("\nDeine Wahl (1-4): ").strip()

        if choice == "1":
            rebuild_index(WORK_DIR, conn)
        elif choice == "2":
            term = input("Suchbegriff eingeben: ").strip()
            if term:
                search_by_name(conn, term)
            else:
                print("   Kein Suchbegriff angegeben.")
        elif choice == "3":
            list_psd_files(conn)
        elif choice == "4" or choice.lower() in {"q", "quit", "exit"}:
            print("\nTschüss! Hakuna Matata! 🦖❤️\n")
            break
        else:
            print("   Ungültige Eingabe – bitte 1, 2, 3 oder 4 wählen.")


if __name__ == "__main__":
    # Mach das Skript ausführbar: einmalig im Terminal `chmod +x gorki.py` ausführen
    main_menu()
