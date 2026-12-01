import type { Dataset } from './types'

export const labels = {
  overview: 'Visão geral',
  players: 'Jogadores',
  matches: 'Partidas',
  heroes: 'Heróis',
  rankings: 'Rankings',
  combinations: 'Composições',
  synergy: 'Sinergia e rivalidades',
  simulator: 'Balancear times',
  foundation: 'Sobre a plataforma',
  account: 'Minha conta',
} as const
export const number = (value: number | null, digits = 0) =>
  value === null
    ? '—'
    : new Intl.NumberFormat('pt-BR', { maximumFractionDigits: digits }).format(value)
export const percent = (value: number | null) => (value === null ? '—' : `${number(value, 1)}%`)
export const duration = (seconds: number | null) =>
  seconds === null
    ? '—'
    : `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`
export const date = (value: string, withTime = false) =>
  new Intl.DateTimeFormat('pt-BR', {
    timeZone: 'America/Cuiaba',
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    ...(withTime ? { hour: '2-digit' as const, minute: '2-digit' as const } : {}),
  }).format(new Date(value))

export function normalize(value: string) {
  return value
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .trim()
}

export async function fetchDataset(signal?: AbortSignal): Promise<Dataset> {
  const response = await fetch('/api/v1/demo/dataset', { signal, cache: 'no-store' })
  if (!response.ok) {
    if (response.status === 404)
      throw new Error(
        'A demonstração não está disponível. Verifique o modo demo e a preparação dos dados locais.',
      )
    throw new Error(
      'Não foi possível carregar os dados. Verifique se a API e o banco local estão disponíveis.',
    )
  }
  const data = (await response.json()) as Dataset
  if (
    data.is_synthetic !== true ||
    data.schema_version !== 'demo-0.1.0' ||
    !Array.isArray(data.matches) ||
    !Array.isArray(data.players) ||
    !data.overview
  ) {
    throw new Error('Os dados recebidos não correspondem à demonstração esperada.')
  }
  return data
}
