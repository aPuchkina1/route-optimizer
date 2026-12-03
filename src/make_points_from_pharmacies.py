# преобразует сырые данные OSM в компактный CSV с точками, который удобно дальше загружать в базу и использовать в алгоритме

import csv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

PHARMACIES_FILE = DATA_DIR / "pharmacies_ulsk.csv"
POINTS_FILE = DATA_DIR / "points_example.csv"


def make_points_from_pharmacies():
    DATA_DIR.mkdir(exist_ok=True)

    if not PHARMACIES_FILE.exists():
        print(f"Файл с аптеками не найден: {PHARMACIES_FILE}")
        return

    with PHARMACIES_FILE.open("r", encoding="utf-8", newline="") as f_in, \
            POINTS_FILE.open("w", encoding="utf-8", newline="") as f_out:

        reader = csv.DictReader(f_in)

        fieldnames = ["id", "x", "y", "name"]
        writer = csv.DictWriter(f_out, fieldnames=fieldnames)
        writer.writeheader()

        count = 0
        for row in reader:
            try:
                x = float(row["x"])
                y = float(row["y"])
            except (KeyError, ValueError):
                continue

            name = row.get("name", "").strip()
            writer.writerow({
                "id": row.get("id", str(count)),
                "x": x,
                "y": y,
                "name": name,
            })
            count += 1

    print(f"Готово. Записано точек: {count}")
    print(f"Файл: {POINTS_FILE}")


if __name__ == "__main__":
    make_points_from_pharmacies()
