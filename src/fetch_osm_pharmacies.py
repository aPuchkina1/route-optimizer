# загрузка аптек из OSM

import csv
from pathlib import Path

import requests

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

OUTPUT_FILE = DATA_DIR / "pharmacies_ulsk.csv"


def fetch_pharmacies_ulsk():
    """
    Получаем аптеки в г. Ульяновск из OpenStreetMap через Overpass API
    и сохраняем в CSV формата id, x, y, name.
    """

    query = """
    [out:json][timeout:60];

    (
      node["amenity"="pharmacy"](54.20,48.25,54.45,48.55);
      way["amenity"="pharmacy"](54.20,48.25,54.45,48.55);
      relation["amenity"="pharmacy"](54.20,48.25,54.45,48.55);
    );
    out center;
    """

    url = "https://overpass-api.de/api/interpreter"
    print("Отправляю запрос к Overpass API...")

    response = requests.post(url, data=query.encode("utf-8"))

    if not response.ok:
        print("Ошибка HTTP:", response.status_code)
        print("Текст ответа Overpass:")
        print(response.text)
        return

    data = response.json()

    response.raise_for_status()

    data = response.json()
    elements = data.get("elements", [])
    print(f"Получено элементов: {len(elements)}")

    with open(OUTPUT_FILE, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "x", "y", "name", "osm_id", "osm_type"])

        count = 0

        for local_id, el in enumerate(elements):
            el_type = el.get("type")
            osm_id = el.get("id")

            tags = el.get("tags", {})
            name = tags.get("name", "Без названия")

            if "center" in el:
                lat = el["center"]["lat"]
                lon = el["center"]["lon"]
            else:
                lat = el.get("lat")
                lon = el.get("lon")

            if lat is None or lon is None:
                continue

            writer.writerow([local_id, lon, lat, name, osm_id, el_type])
            count += 1

    print(f"Сохранено аптек: {count}")
    print(f"Файл: {OUTPUT_FILE}")

if __name__ == "__main__":
    fetch_pharmacies_ulsk()
