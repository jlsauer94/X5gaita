import { afterEach, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import type { SupabaseClient } from '@supabase/supabase-js'
import { PublishedDashboard } from './PublishedDashboard'

const client = {
  auth: {
    getSession: async () => ({ data: { session: { access_token: 'synthetic-ui-token' } } }),
  },
} as unknown as SupabaseClient

function fixture(snapshot: unknown) {
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        publication_id: 'publication-fixture',
        snapshot,
      }),
    }),
  )
  render(
    <QueryClientProvider
      client={
        new QueryClient({
          defaultOptions: { queries: { retry: false, gcTime: 0 } },
        })
      }
    >
      <PublishedDashboard
        client={client}
        userId="fixture-user"
        page="overview"
        search=""
        selectedPlayer={null}
        onSelectPlayer={vi.fn()}
      />
    </QueryClientProvider>,
  )
}

afterEach(() => vi.unstubAllGlobals())

it('shows a pending publication without synthetic fallback', async () => {
  fixture(null)
  expect(await screen.findByText('Publicação oficial pendente')).toBeVisible()
  expect(screen.getByRole('status')).toHaveTextContent(
    'Dados de demonstração não serão usados como substituto',
  )
})

it('renders snapshot metrics and historical publication identity', async () => {
  fixture({
    formula_version: 'basic-1.0.0',
    catalogs: {
      players: [{ id: 'player-1', display_name: 'Nome histórico' }],
      heroes: [{ id: 'hero-1', name: 'Herói histórico' }],
    },
    matches: [
      {
        id: 'match-1',
        payload: {
          started_at: '2026-01-01T12:00:00Z',
          duration_seconds: 2400,
          winner: 'radiant',
          participants: [{ player_id: 'player-1', hero_id: 'hero-1' }],
        },
      },
    ],
    statistics: {
      matches: 1,
      participations: 10,
      players: [
        {
          player_id: 'player-1',
          matches: 1,
          wins: 1,
          win_rate: 100,
          wilson_95: [0.2065, 1],
          kda_aggregate: 3,
          metrics: {
            kda: { mean: 3, observations: 1, eligible: 1, coverage: 1 },
            net_worth_per_minute: { mean: 500, observations: 1, eligible: 1, coverage: 1 },
          },
        },
      ],
      heroes: [{ hero_id: 'hero-1', picks: 1, wins: 1, pick_rate: 100, win_rate: 100 }],
      match_metrics: [],
    },
  })
  expect(await screen.findByText('Destaques do lobby')).toBeVisible()
  expect(screen.getByText('Nome histórico')).toBeVisible()
  expect(screen.getByText(/dados oficiais publicados, não cadastro atual/i)).toBeVisible()
})
