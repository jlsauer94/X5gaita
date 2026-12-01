import { afterEach, describe, expect, it, vi } from 'vitest'
import { act, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import type { AuthChangeEvent, Session } from '@supabase/supabase-js'
import { AuthProvider } from './AuthProvider'
import { useAuth } from './context'

const sdk = vi.hoisted(() => ({
  createClient: vi.fn(),
  getSession: vi.fn(),
  signOut: vi.fn(),
  unsubscribe: vi.fn(),
  stopAutoRefresh: vi.fn(),
  listener: null as ((event: AuthChangeEvent, session: Session | null) => void) | null,
}))
vi.mock('@supabase/supabase-js', () => ({ createClient: sdk.createClient }))

function Probe() {
  const auth = useAuth()
  return (
    <>
      <span>{auth.session ? 'signed in' : 'signed out'}</span>
      <span>{auth.recovery ? 'recovery' : 'normal'}</span>
      <button onClick={() => auth.logout()}>Logout</button>
    </>
  )
}

afterEach(() => {
  vi.clearAllMocks()
  vi.unstubAllGlobals()
  localStorage.clear()
  window.location.hash = ''
})

describe('Supabase session lifecycle with mocked SDK', () => {
  it.each([false, true])(
    'clears local session and private caches (provider failure: %s)',
    async (providerFailure) => {
      const session = {
        access_token: 'ui-only-test-token',
        user: { id: 'synthetic-user' },
      } as Session
      sdk.getSession.mockResolvedValue({ data: { session } })
      sdk.signOut.mockResolvedValue({ error: null })
      if (providerFailure) sdk.signOut.mockRejectedValueOnce(new Error('synthetic provider outage'))
      sdk.createClient.mockReturnValue({
        auth: {
          getSession: sdk.getSession,
          signOut: sdk.signOut,
          stopAutoRefresh: sdk.stopAutoRefresh,
          onAuthStateChange: (listener: typeof sdk.listener) => {
            sdk.listener = listener
            return { data: { subscription: { unsubscribe: sdk.unsubscribe } } }
          },
        },
      })
      const fetcher = vi.fn().mockImplementation(async (url: string) => ({
        ok: true,
        status: url.endsWith('/logout') ? 204 : 200,
        json: async () => ({
          enabled: true,
          supabase_url: 'https://test.supabase.co',
          publishable_key: 'sb_publishable_test',
        }),
      }))
      vi.stubGlobal('fetch', fetcher)
      const cache = new QueryClient({ defaultOptions: { queries: { retry: false } } })
      cache.setQueryData(['private', 'example'], { sensitive: 'test-fixture' })
      localStorage.setItem('nqs-auth-session', 'test-fixture')
      render(
        <QueryClientProvider client={cache}>
          <AuthProvider>
            <Probe />
          </AuthProvider>
        </QueryClientProvider>,
      )
      await screen.findByText('signed in')
      expect(sdk.createClient).toHaveBeenCalledWith(
        'https://test.supabase.co',
        'sb_publishable_test',
        expect.objectContaining({
          auth: expect.objectContaining({
            flowType: 'pkce',
            persistSession: true,
            storageKey: 'nqs-auth-session',
          }),
        }),
      )
      act(() => sdk.listener?.('PASSWORD_RECOVERY', session))
      expect(window.location.hash).toBe('#account')
      expect(screen.getByText('recovery')).toBeInTheDocument()
      await userEvent.setup().click(screen.getByRole('button', { name: 'Logout' }))
      await waitFor(() => expect(screen.getByText('signed out')).toBeInTheDocument())
      expect(fetcher).toHaveBeenCalledWith(
        '/api/v1/auth/logout',
        expect.objectContaining({
          method: 'POST',
          headers: expect.objectContaining({ Authorization: 'Bearer ui-only-test-token' }),
        }),
      )
      expect(sdk.signOut).toHaveBeenCalledWith({ scope: 'local' })
      expect(cache.getQueryData(['private', 'example'])).toBeUndefined()
      expect(localStorage.getItem('nqs-auth-session')).toBeNull()
    },
  )
})
