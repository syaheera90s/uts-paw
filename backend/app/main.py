from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Item, Kategori
from app.ai import router as ai_router

app = FastAPI(title="API Koleksi Tanaman Hias (UTS PAW)")
app.include_router(ai_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class KategoriIn(BaseModel):
    nama: str


class KategoriOut(KategoriIn):
    id: int
    model_config = {"from_attributes": True}


class ItemIn(BaseModel):
    judul: str
    kategori: str
    namaLatin: str
    frekuensiSiram: str
    kebutuhanCahaya: str
    deskripsi: str | None = None


class ItemOut(BaseModel):
    id: str
    judul: str
    kategori: str
    namaLatin: str
    frekuensiSiram: str
    kebutuhanCahaya: str
    deskripsi: str | None = None


def _to_item_out(item: Item) -> ItemOut:
    return ItemOut(
        id=str(item.id),
        judul=item.judul,
        kategori=item.kategori_rel.nama,
        namaLatin=item.nama_latin,
        frekuensiSiram=item.frekuensi_siram,
        kebutuhanCahaya=item.kebutuhan_cahaya,
        deskripsi=item.deskripsi,
    )


def _get_or_create_kategori(db: Session, nama_kategori: str) -> Kategori:
    kat = db.scalar(select(Kategori).where(Kategori.nama == nama_kategori))
    if not kat:
        kat = Kategori(nama=nama_kategori)
        db.add(kat)
        db.flush()
    return kat


@app.get("/kategori", response_model=list[KategoriOut])
def list_kategori(db: Session = Depends(get_db)):
    return db.scalars(select(Kategori).order_by(Kategori.id)).all()


@app.post("/kategori", response_model=KategoriOut, status_code=status.HTTP_201_CREATED)
def create_kategori(payload: KategoriIn, db: Session = Depends(get_db)):
    existing = db.scalar(select(Kategori).where(Kategori.nama == payload.nama))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Kategori sudah ada")
    kat = Kategori(nama=payload.nama)
    db.add(kat)
    db.commit()
    db.refresh(kat)
    return kat


@app.get("/item", response_model=list[ItemOut])
def list_item(db: Session = Depends(get_db)):
    items = db.scalars(select(Item).options(joinedload(Item.kategori_rel)).order_by(Item.id)).all()
    return [_to_item_out(i) for i in items]


@app.post("/item", response_model=ItemOut, status_code=status.HTTP_201_CREATED)
def create_item(payload: ItemIn, db: Session = Depends(get_db)):
    kat = _get_or_create_kategori(db, payload.kategori)
    item = Item(
        judul=payload.judul,
        nama_latin=payload.namaLatin,
        frekuensi_siram=payload.frekuensiSiram,
        kebutuhan_cahaya=payload.kebutuhanCahaya,
        deskripsi=payload.deskripsi,
        kategori_id=kat.id,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return _to_item_out(item)


@app.put("/item/{item_id}", response_model=ItemOut)
def update_item(item_id: int, payload: ItemIn, db: Session = Depends(get_db)):
    item = db.scalar(select(Item).options(joinedload(Item.kategori_rel)).where(Item.id == item_id))
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item tidak ditemukan")
    kat = _get_or_create_kategori(db, payload.kategori)
    item.judul = payload.judul
    item.nama_latin = payload.namaLatin
    item.frekuensi_siram = payload.frekuensiSiram
    item.kebutuhan_cahaya = payload.kebutuhanCahaya
    item.deskripsi = payload.deskripsi
    item.kategori_id = kat.id
    db.commit()
    db.refresh(item)
    return _to_item_out(item)


@app.delete("/item/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int, db: Session = Depends(get_db)):
    item = db.scalar(select(Item).where(Item.id == item_id))
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item tidak ditemukan")
    db.delete(item)
    db.commit()
