import csv

from sqlalchemy import select, text

from .data_loader import DEFAULT_POINTS_FILE
from .db import SessionLocal, init_db
from .models_db import DatasetEntity, PointEntity


def seed_db():
    init_db()

    with SessionLocal() as session:
        # Keep the check and initial import in the same SQLite write transaction.
        session.execute(text("BEGIN IMMEDIATE"))
        dataset = session.get(DatasetEntity, 1)
        if dataset is None:
            dataset = DatasetEntity(id=1, name="Аптеки Ульяновска (OSM)")
            session.add(dataset)
            session.flush()

        existing_point = session.scalar(
            select(PointEntity.id).where(PointEntity.dataset_id == dataset.id).limit(1)
        )
        if existing_point is not None:
            print("Демонстрационные точки уже загружены.")
            return

        with DEFAULT_POINTS_FILE.open("r", encoding="utf-8", newline="") as file:
            points = [
                PointEntity(
                    dataset_id=dataset.id,
                    index=index,
                    x=float(row["x"]),
                    y=float(row["y"]),
                    name=(row.get("name") or "").strip() or f"Аптека {index + 1}",
                )
                for index, row in enumerate(csv.DictReader(file))
            ]

        if len(points) < 3:
            raise ValueError("Для демонстрационного набора нужны хотя бы три точки.")
        session.add_all(points)
        session.commit()
        print(f"Загружено точек: {len(points)}")


if __name__ == "__main__":
    seed_db()
