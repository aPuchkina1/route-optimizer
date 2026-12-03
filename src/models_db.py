# Тут описаны классы, которые соответствуют таблицам в БД

from datetime import datetime

from sqlalchemy import Column, Integer, Float, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship, Mapped, mapped_column

from .db import Base


class DatasetEntity(Base):
    __tablename__ = "datasets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    points: Mapped[list["PointEntity"]] = relationship("PointEntity", back_populates="dataset")
    ga_runs: Mapped[list["GARun"]] = relationship("GARun", back_populates="dataset")


class PointEntity(Base):
    __tablename__ = "points"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id"), nullable=False)
    index: Mapped[int] = mapped_column(Integer, nullable=False)

    x: Mapped[float] = mapped_column(Float, nullable=False)
    y: Mapped[float] = mapped_column(Float, nullable=False)

    name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    dataset: Mapped["DatasetEntity"] = relationship("DatasetEntity", back_populates="points")


class GARun(Base):
    __tablename__ = "ga_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id"), nullable=False)

    population_size: Mapped[int] = mapped_column(Integer, nullable=False)
    generations: Mapped[int] = mapped_column(Integer, nullable=False)
    crossover_rate: Mapped[float] = mapped_column(Float, nullable=False)
    mutation_rate: Mapped[float] = mapped_column(Float, nullable=False)
    elite_size: Mapped[int] = mapped_column(Integer, nullable=False)

    best_length: Mapped[float] = mapped_column(Float, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow
    )

    dataset: Mapped["DatasetEntity"] = relationship("DatasetEntity", back_populates="ga_runs")
    routes: Mapped[list["RouteEntity"]] = relationship("RouteEntity", back_populates="ga_run")


class RouteEntity(Base):
    __tablename__ = "routes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ga_run_id: Mapped[int] = mapped_column(ForeignKey("ga_runs.id"), nullable=False)

    total_length: Mapped[float] = mapped_column(Float, nullable=False)

    ga_run: Mapped["GARun"] = relationship("GARun", back_populates="routes")
    steps: Mapped[list["RouteStepEntity"]] = relationship("RouteStepEntity", back_populates="route")


class RouteStepEntity(Base):
    __tablename__ = "route_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    route_id: Mapped[int] = mapped_column(ForeignKey("routes.id"), nullable=False)

    step_index: Mapped[int] = mapped_column(Integer, nullable=False)
    point_index: Mapped[int] = mapped_column(Integer, nullable=False)

    route: Mapped["RouteEntity"] = relationship("RouteEntity", back_populates="steps")
