import { useRef, useState } from 'react'

const API_URL = 'http://localhost:8000'

export default function Ringkas() {
  const [teks, setTeks] = useState('')
  const [memuat, setMemuat] = useState(false)
  const [galat, setGalat] = useState('')
  const [hasil, setHasil] = useState(null)
  const abortRef = useRef(null)

  async function handleRingkas(e) {
    e.preventDefault()
    setGalat('')
    setHasil(null)
    setMemuat(true)

    const controller = new AbortController()
    abortRef.current = controller

    try {
      const res = await fetch(`${API_URL}/ringkas`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ teks }),
        signal: controller.signal,
      })
      if (!res.ok) {
        if (res.status === 502) {
          throw new Error('Layanan AI gagal merespons dengan format yang valid (502 Bad Gateway).')
        }
        const errData = await res.json().catch(() => ({}))
        throw new Error(errData.detail?.[0]?.msg || errData.detail || `Galat ${res.status}`)
      }
      const data = await res.json()
      setHasil({
        kategori: data.kategori,
        poinText: data.poin.join('\n'),
      })
    } catch (err) {
      if (err.name === 'AbortError') {
        setGalat('Permintaan dibatalkan oleh pengguna.')
      } else {
        setGalat(err.message || 'Tidak dapat terhubung ke server FastAPI.')
      }
    } finally {
      setMemuat(false)
      abortRef.current = null
    }
  }

  function handleBatal() {
    abortRef.current?.abort()
  }

  return (
    <main style={{ maxWidth: 680, margin: '2rem auto', padding: '0 1rem' }}>
      <h1>Ringkas & Saran Kategori AI</h1>
      <p>Masukkan deskripsi tanaman hias (minimal 50 karakter) untuk diringkas dan dikategorikan oleh AI.</p>

      <form onSubmit={handleRingkas}>
        <textarea
          rows={5}
          value={teks}
          onChange={(e) => setTeks(e.target.value)}
          placeholder="Contoh: Tanaman hias daun berlubang yang menyukai cahaya tidak langsung..."
          style={{ width: '100%', padding: '0.75rem', marginBottom: '0.75rem' }}
          disabled={memuat}
        />
        <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
          <button type="submit" disabled={memuat || teks.trim().length < 50}>
            {memuat ? 'Memproses...' : 'Ringkas'}
          </button>
          {memuat && (
            <button type="button" onClick={handleBatal}>
              Batalkan
            </button>
          )}
        </div>
      </form>

      {memuat && (
        <p style={{ marginTop: '1rem', fontStyle: 'italic' }}>
          Sedang memproses dengan AI... (perkiraan 2–5 detik)
        </p>
      )}

      {galat && (
        <p style={{ marginTop: '1rem', color: '#b91c1c', fontWeight: 600 }}>
          Galat: {galat}
        </p>
      )}

      {hasil && (
        <section style={{ marginTop: '1.5rem', padding: '1rem', border: '1px solid #cbd5e1', borderRadius: 8 }}>
          <span style={{ display: 'inline-block', padding: '0.2rem 0.6rem', background: '#e0f2fe', color: '#0369a1', borderRadius: 4, fontSize: '0.85rem', fontWeight: 600, marginBottom: '0.75rem' }}>
            Dibuat AI (dapat diedit)
          </span>

          <div style={{ marginBottom: '0.75rem' }}>
            <label style={{ display: 'block', fontWeight: 600, marginBottom: '0.25rem' }}>
              Saran Kategori:
            </label>
            <input
              type="text"
              value={hasil.kategori}
              onChange={(e) => setHasil({ ...hasil, kategori: e.target.value })}
              style={{ width: '100%', padding: '0.5rem' }}
            />
          </div>

          <div>
            <label style={{ display: 'block', fontWeight: 600, marginBottom: '0.25rem' }}>
              Ringkasan Poin Perawatan:
            </label>
            <textarea
              rows={4}
              value={hasil.poinText}
              onChange={(e) => setHasil({ ...hasil, poinText: e.target.value })}
              style={{ width: '100%', padding: '0.5rem' }}
            />
          </div>
        </section>
      )}
    </main>
  )
}
