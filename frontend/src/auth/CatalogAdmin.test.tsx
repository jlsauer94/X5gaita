import { afterEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import type { SupabaseClient } from '@supabase/supabase-js'
import { AuthContext } from './context'
import { CatalogAdmin } from './CatalogAdmin'

const client = {
  auth: { getSession: async () => ({ data: { session: { access_token: 'synthetic-ui-token' } } }) },
} as unknown as SupabaseClient
const fixture = {
  id: 'synthetic-player',
  display_name: 'Fixture player',
  active: true,
  revision: 3,
}
function renderCatalog(fetcher: ReturnType<typeof vi.fn>) {
  vi.stubGlobal('fetch', fetcher)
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
        <CatalogAdmin userId="synthetic-admin" />
      </AuthContext.Provider>
    </QueryClientProvider>,
  )
}
afterEach(() => vi.unstubAllGlobals())

describe('administrative catalog forms with controlled API responses', () => {
  it('creates a player without competitive data or synthetic flags', async () => {
    const fetcher = vi.fn().mockImplementation(async (_url: string, request?: RequestInit) => ({
      ok: true,
      status: request?.method === 'POST' ? 201 : 200,
      json: async () => (request?.method === 'POST' ? fixture : []),
    }))
    renderCatalog(fetcher)
    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Novo registro' }))
    await user.type(screen.getByLabelText('Nome'), 'New fixture')
    await user.click(screen.getByRole('button', { name: 'Salvar registro' }))
    await waitFor(() =>
      expect(fetcher).toHaveBeenCalledWith(
        '/api/v1/admin/catalog',
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({ kind: 'players', active: true, display_name: 'New fixture' }),
        }),
      ),
    )
  })

  it('archives with expected revision and preserves conflict feedback', async () => {
    const fetcher = vi.fn().mockImplementation(async (_url: string, request?: RequestInit) => ({
      ok: request?.method !== 'PATCH',
      status: request?.method === 'PATCH' ? 409 : 200,
      json: async () =>
        request?.method === 'PATCH'
          ? { detail: 'Registro alterado. Recarregue antes de salvar.' }
          : [fixture],
    }))
    renderCatalog(fetcher)
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Editar' }))
    await user.click(screen.getByRole('checkbox'))
    await user.click(screen.getByRole('button', { name: 'Salvar registro' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Recarregue antes de salvar')
    expect(fetcher).toHaveBeenCalledWith(
      '/api/v1/admin/catalog/synthetic-player',
      expect.objectContaining({
        method: 'PATCH',
        body: JSON.stringify({
          kind: 'players',
          active: false,
          expected_revision: 3,
          display_name: 'Fixture player',
        }),
      }),
    )
  })

  it('makes the private draft boundary visible and audit read-only', async () => {
    renderCatalog(vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => [] }))
    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Partidas' }))
    expect(screen.getByText(/Partidas são rascunhos privados/)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Auditoria' }))
    expect(screen.queryByRole('button', { name: 'Novo registro' })).not.toBeInTheDocument()
  })
})
