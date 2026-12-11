"""Tables per SRS §8.1 (names in Indonesian)."""
from datetime import UTC, datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class SumberDokumen(Base):
    __tablename__ = "sumber_dokumen"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    judul: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)
    jenis: Mapped[str] = mapped_column(String)
    penerbit: Mapped[str] = mapped_column(String)
    tanggal_terbit: Mapped[str] = mapped_column(String)
    tanggal_akses: Mapped[str] = mapped_column(String)
    prioritas: Mapped[str] = mapped_column(String)


class Panduan(Base):
    __tablename__ = "panduan"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    judul: Mapped[str] = mapped_column(Text)
    deskripsi: Mapped[str] = mapped_column(Text)
    ringkasan_json: Mapped[str] = mapped_column(Text, default="[]")


class LangkahPanduan(Base):
    __tablename__ = "langkah_panduan"
    __table_args__ = (UniqueConstraint("panduan_id", "urutan"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    panduan_id: Mapped[int] = mapped_column(ForeignKey("panduan.id"))
    urutan: Mapped[int] = mapped_column(Integer)
    judul: Mapped[str] = mapped_column(Text)
    isi: Mapped[str] = mapped_column(Text)
    sumber_id: Mapped[str] = mapped_column(ForeignKey("sumber_dokumen.id"))


class Sesi(Base):
    __tablename__ = "sesi"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    dibuat_pada: Mapped[datetime] = mapped_column(DateTime, default=_now)


class Pesan(Base):
    __tablename__ = "pesan"
    __table_args__ = (Index("ix_pesan_dibuat_pada", "dibuat_pada"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sesi_id: Mapped[str] = mapped_column(ForeignKey("sesi.id"))
    peran: Mapped[str] = mapped_column(String)  # user | assistant
    isi_tersamar: Mapped[str] = mapped_column(Text)
    sumber_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    skor_teratas: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str | None] = mapped_column(String, nullable=True)
    masked: Mapped[int] = mapped_column(Integer, default=0)
    guide_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    guide_step: Mapped[int | None] = mapped_column(Integer, nullable=True)
    latensi_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dibuat_pada: Mapped[datetime] = mapped_column(DateTime, default=_now)


class UmpanBalik(Base):
    __tablename__ = "umpan_balik"
    __table_args__ = (CheckConstraint("nilai IN (1, -1)"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pesan_id: Mapped[int] = mapped_column(ForeignKey("pesan.id"), unique=True)
    nilai: Mapped[int] = mapped_column(Integer)
    komentar: Mapped[str | None] = mapped_column(Text, nullable=True)
    dibuat_pada: Mapped[datetime] = mapped_column(DateTime, default=_now)
