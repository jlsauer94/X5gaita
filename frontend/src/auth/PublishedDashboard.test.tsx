import { afterEach, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import type { SupabaseClient } from '@supabase/supabase-js'
import { PublishedDashboard } from './PublishedDashboard'

const client = {
  auth: {
    getSession: async () => ({ data: { session: { access_token: 'synthetic-ui-token' } } }),
  },
} as unknown as SupabaseClient

function fixture(snapshot: unknown, page: 'overview' | 'combinations' | 'simulator' = 'overview') {
  const fetcher = vi.fn().mockImplementation(async (url: string) => ({
    ok: true,
    status: 200,
    json: async () =>
      url.endsWith('/simulator/balance')
        ? {
            eligible: true,
            radiant: ['p0', 'p1', 'p2', 'p3', 'p4'],
            dire: ['p5', 'p6', 'p7', 'p8', 'p9'],
            radiant_rating: 1500,
            dire_rating: 1500,
            difference: 0,
          }
        : { publication_id: 'publication-fixture', snapshot },
  }))
  vi.stubGlobal('fetch', fetcher)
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
        page={page}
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

it('shows combinations from the immutable snapshot with Wilson bounds', async () => {
  fixture(
    {
      formula_version: 'basic-1.0.0',
      catalogs: {
        players: [
          { id: 'p0', display_name: 'Jogador Alfa' },
          { id: 'p1', display_name: 'Jogador Beta' },
        ],
        heroes: [],
      },
      matches: [],
      statistics: {
        matches: 3,
        participations: 30,
        players: [],
        heroes: [],
        combinations: [
          {
            player_ids: ['p0', 'p1'],
            size: 2,
            matches: 3,
            wins: 2,
            win_rate: 66.67,
            wilson_95: [0.2076, 0.9385],
          },
        ],
        match_metrics: [],
      },
    },
    'combinations',
  )
  expect(await screen.findByText('Composições de aliados')).toBeVisible()
  expect(screen.getByText('Jogador Alfa + Jogador Beta')).toBeVisible()
  expect(screen.getByText('20.8–93.8%')).toBeVisible()
})

it('submits exactly ten selected players to the published balance endpoint', async () => {
  const user = userEvent.setup()
  fixture(
    {
      formula_version: 'basic-1.0.0',
      catalogs: {
        players: Array.from({ length: 10 }, (_, index) => ({
          id: `p${index}`,
          display_name: `p${index}`,
        })),
        heroes: [],
      },
      matches: [],
      statistics: {
        matches: 1,
        participations: 10,
        players: Array.from({ length: 10 }, (_, index) => ({
          player_id: `p${index}`,
          matches: 1,
          wins: 1,
          win_rate: 100,
          wilson_95: [0.2, 1],
          kda_aggregate: 1,
          metrics: {},
        })),
        heroes: [],
        combinations: [],
        match_metrics: [],
      },
    },
    'simulator',
  )
  for (let index = 0; index < 10; index += 1) {
    await user.click(await screen.findByLabelText(`p${index}`))
  }
  await user.click(screen.getByRole('button', { name: 'Sugerir times' }))
  expect(await screen.findByRole('heading', { name: 'Radiant' })).toBeVisible()
  expect(screen.getByRole('heading', { name: 'Dire' })).toBeVisible()
})
