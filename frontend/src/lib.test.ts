import { afterEach, describe, expect, it, vi } from 'vitest'
import { date, duration, fetchDataset, normalize, number, percent } from './lib'

afterEach(() => vi.unstubAllGlobals())

describe('formatting and identity search', () => {
  it('preserves missing values, precision and Cuiaba date boundaries', () => {
    expect(number(null)).toBe('—')
    expect(percent(null)).toBe('—')
    expect(duration(null)).toBe('—')
    expect(duration(2465)).toBe('41:05')
    expect(normalize('  Agilidade / CRISTÁL  ')).toBe('agilidade / cristal')
    expect(date('2026-01-04T00:00:00Z')).toContain('03')
  })
})

describe('demo data boundary', () => {
  it('rejects network errors without falling back to fabricated content', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 503 }))
    await expect(fetchDataset()).rejects.toThrow('API e o banco')
  })
  it('rejects disabled demo and non-synthetic responses', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 404 }))
    await expect(fetchDataset()).rejects.toThrow('demonstração não está disponível')
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({ ok: true, json: async () => ({ is_synthetic: false }) }),
    )
    await expect(fetchDataset()).rejects.toThrow('demonstração esperada')
  })
})
