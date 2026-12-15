import asyncio
import os
from typing import Literal
import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, ValidationError

router = APIRouter(tags=["AI"])

SISTEM_PROMPT = (
    "Kamu adalah asisten botani untuk koleksi tanaman hias. "
    "Ringkas teks deskripsi tanaman menjadi 1 sampai 3 poin perawatan singkat "
    "dan tentukan 1 kategori paling sesuai. "
    "Balas HANYA dalam format JSON valid dengan kunci: "
    '{"poin": ["..."], "kategori": "Tumbuhan Epifit | Tumbuhan Semak | Tumbuhan Perdu | Tumbuhan Merambat | Lainnya"}.'
)


class TeksIn(BaseModel):
    # NIM 123140178 -> A = 8, batas atas = 4000 + 100*8 = 4800
    teks: str = Field(..., min_length=50, max_length=4800)


class Ringkasan(BaseModel):
    poin: list[str] = Field(..., min_length=1, max_length=3)
    kategori: Literal[
        "Tumbuhan Epifit",
        "Tumbuhan Semak",
        "Tumbuhan Perdu",
        "Tumbuhan Merambat",
        "Lainnya",
    ]


async def tanya_llm(sistem: str, isi: str) -> Ringkasan:
    base_url = os.environ.get("LLM_BASE_URL", "http://localhost:11434/v1").rstrip("/")
    model = os.environ.get("LLM_MODEL", "llama3.2")
    api_key = os.environ.get("LLM_API_KEY", "")

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": sistem},
            {"role": "user", "content": isi},
        ],
        "temperature": 0.2,
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(f"{base_url}/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            konten = resp.json()["choices"][0]["message"]["content"]
            return Ringkasan.model_validate_json(konten)
    except (httpx.HTTPError, KeyError, IndexError, ValidationError) as err:
        raise HTTPException(status_code=502, detail=f"Gagal memproses respons AI: {err}")


@router.post("/ringkas", response_model=Ringkasan)
async def ringkas_teks(payload: TeksIn):
    mode = os.environ.get("LLM_MODE", "tiruan")
    if mode == "tiruan":
        # Jeda buatan agar tombol Batal (AbortController) mudah diuji
        await asyncio.sleep(1.5)
        return Ringkasan(
            poin=[
                "Letakkan di tempat dengan cahaya tidak langsung.",
                "Siram secara teratur saat media tanam mulai mengering.",
                "Gunakan media tanam yang gembur dan memiliki drainase baik.",
            ],
            kategori="Tumbuhan Merambat",
        )
    return await tanya_llm(SISTEM_PROMPT, payload.teks)
