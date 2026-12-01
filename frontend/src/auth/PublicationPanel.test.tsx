import { afterEach, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import type { SupabaseClient } from '@supabase/supabase-js'
import { AuthContext } from './context'
import { PublicationPanel } from './PublicationPanel'

function setup(admin: boolean) {
  const fetcher = vi.fn(async (url: string) => ({
    ok: true,
    status: 200,
    json: async () =>
      url.endsWith('/runs')
        ? [{ id: 'run-fixture', matches: 1, formula_version: 'basic-1.0.0' }]
        : {
            publication_id: 'previous-fixture',
            snapshot: {
              catalogs: { players: [{ id: 'player', display_name: 'Nome histórico' }] },
              statistics: {
                matches: 1,
                players: [
                  { player_id: 'player', matches: 1, wins: 1, win_rate: 100, kda_aggregate: 3 },
                ],
              },
            },
          },
  }))
  vi.stubGlobal('fetch', fetcher)
  const client = {
    auth: {
      getSession: async () => ({ data: { session: { access_token: 'synthetic-ui-token' } } }),
    },
  } as unknown as SupabaseClient
  render(
    <QueryClientProvider
      client={new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })}
    >
      <AuthContext.Provider
        value={{
          client,
          session: null,
          initializing: false,
          configError: null,
          recovery: false,
          setRecovery: vi.fn(),
          logout: vi.fn(),
        }}
      >
        <PublicationPanel userId="fixture" admin={admin} />
      </AuthContext.Provider>
    </QueryClientProvider>,
  )
  return fetcher
}
afterEach(() => vi.unstubAllGlobals())

it('reads published names and metrics without admin controls', async () => {
  const fetcher = setup(false)
  expect(await screen.findByText('Nome histórico')).toBeVisible()
  expect(screen.queryByText('Processar partidas confirmadas')).not.toBeInTheDocument()
  expect(fetcher.mock.calls.every(([url]) => url.endsWith('/publications/current'))).toBe(true)
})

it('requires a reason and sends the current publication for concurrency protection', async () => {
  const fetcher = setup(true)
  const user = userEvent.setup()
  const publish = await screen.findByRole('button', { name: 'Publicar' })
  expect(publish).toBeDisabled()
  await user.type(
    screen.getByLabelText('Motivo da publicação ou restauração'),
    'Publicação revisada',
  )
  await user.click(publish)
  await waitFor(() =>
    expect(fetcher).toHaveBeenCalledWith(
      '/api/v1/admin/publication',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({
          run_id: 'run-fixture',
          expected_publication_id: 'previous-fixture',
          reason: 'Publicação revisada',
        }),
      }),
    ),
  )
})
