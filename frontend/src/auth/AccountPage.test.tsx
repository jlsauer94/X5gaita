import { describe, it, expect, vi, afterEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import type { SupabaseClient, Session } from '@supabase/supabase-js'
import { AuthContext } from './context'
import type { AuthState } from './types'
import { AccountPage } from './AccountPage'

const getSession = vi
  .fn()
  .mockResolvedValue({ data: { session: { access_token: 'test-ui-token' } } })
const signInWithPassword = vi.fn().mockResolvedValue({ error: null })
const signUp = vi.fn().mockResolvedValue({ error: null })
const resetPasswordForEmail = vi.fn().mockResolvedValue({ error: null })
const updateUser = vi.fn().mockResolvedValue({ error: null })
const client = {
  auth: { getSession, signInWithPassword, signUp, resetPasswordForEmail, updateUser },
} as unknown as SupabaseClient

function setup(values: Partial<AuthState> = {}) {
  const state: AuthState = {
    client,
    session: null,
    initializing: false,
    configError: null,
    recovery: false,
    setRecovery: vi.fn(),
    logout: vi.fn().mockResolvedValue(null),
    ...values,
  }
  const cache = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })
  render(
    <QueryClientProvider client={cache}>
      <AuthContext.Provider value={state}>
        <AccountPage />
      </AuthContext.Provider>
    </QueryClientProvider>,
  )
  return state
}

afterEach(() => {
  vi.clearAllMocks()
  vi.unstubAllGlobals()
})

describe('account forms with controlled provider responses', () => {
  it('does not offer simulated accounts without Supabase configuration', async () => {
    setup({ client: null })
    expect(screen.getByText('Supabase ainda não configurado')).toBeInTheDocument()
    expect(screen.queryByLabelText('E-mail')).not.toBeInTheDocument()
  })

  it('submits login only to the provider and uses generic failures', async () => {
    signInWithPassword.mockResolvedValueOnce({ error: { message: 'private provider details' } })
    setup()
    const user = userEvent.setup()
    await user.type(screen.getByLabelText('E-mail'), 'fixture@example.invalid')
    await user.type(screen.getByLabelText('Senha'), 'not-a-real-password')
    await user.click(screen.getByRole('button', { name: 'Entrar na minha conta' }))
    expect(signInWithPassword).toHaveBeenCalledWith({
      email: 'fixture@example.invalid',
      password: 'not-a-real-password',
    })
    expect(await screen.findByRole('alert')).not.toHaveTextContent('private provider details')
  })

  it('requests signup confirmation without requesting any administrator role', async () => {
    setup()
    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Criar conta' }))
    await user.type(screen.getByLabelText('E-mail'), 'fixture@example.invalid')
    await user.type(screen.getByLabelText('Senha'), 'not-a-real-password')
    await user.click(screen.getByRole('button', { name: 'Solicitar cadastro' }))
    expect(signUp).toHaveBeenCalledWith({
      email: 'fixture@example.invalid',
      password: 'not-a-real-password',
      options: { emailRedirectTo: `${window.location.origin}/#account` },
    })
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Após confirmar, entre e aguarde aprovação',
    )
  })

  it('recovery response does not reveal whether an address exists', async () => {
    setup()
    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Recuperar senha' }))
    await user.type(screen.getByLabelText('E-mail'), 'fixture@example.invalid')
    await user.click(screen.getByRole('button', { name: 'Enviar instruções' }))
    expect(resetPasswordForEmail).toHaveBeenCalledWith('fixture@example.invalid', {
      redirectTo: `${window.location.origin}/#account`,
    })
    expect(await screen.findByRole('status')).toHaveTextContent('Se houver uma conta elegível')
  })
})

describe('account permissions in the interface', () => {
  const session = { user: { id: 'test-ui-user' }, access_token: 'test-ui-token' } as Session
  function profile(status: string, role = 'PLAYER') {
    return {
      user_id: session.user.id,
      email: 'fixture@example.invalid',
      display_name: 'Test fixture',
      avatar_color: '#DC4242',
      status,
      role,
      player_id: null,
      created_at: '2026-01-01T00:00:00Z',
    }
  }
  it('pending account sees its status without admin controls', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => profile('PENDING') }),
    )
    setup({ session })
    expect(await screen.findByText('Aguardando aprovação')).toBeInTheDocument()
    expect(screen.queryByText('Administração de acesso')).not.toBeInTheDocument()
    expect(screen.queryByText('Meu jogador competitivo')).not.toBeInTheDocument()
  })

  it('blocked account cannot edit a profile or ask for a player link', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => profile('BLOCKED') }),
    )
    setup({ session })
    expect(await screen.findByText('Conta bloqueada')).toBeInTheDocument()
    expect(screen.queryByLabelText('Nome de exibição')).not.toBeInTheDocument()
    expect(screen.queryByText('Meu jogador competitivo')).not.toBeInTheDocument()
  })

  it('profile update submits only the allowed fields', async () => {
    const fetcher = vi.fn().mockImplementation(async (url: string) => ({
      ok: true,
      status: 200,
      json: async () => (url.endsWith('/auth/me') ? profile('APPROVED') : []),
    }))
    vi.stubGlobal('fetch', fetcher)
    setup({ session })
    const input = await screen.findByLabelText('Nome de exibição')
    const user = userEvent.setup()
    await user.clear(input)
    await user.type(input, 'Novo nome')
    await user.click(screen.getByRole('button', { name: 'Salvar perfil' }))
    await waitFor(() =>
      expect(fetcher).toHaveBeenCalledWith(
        '/api/v1/auth/me',
        expect.objectContaining({
          method: 'PATCH',
          body: JSON.stringify({ display_name: 'Novo nome', avatar_color: '#DC4242' }),
        }),
      ),
    )
  })
})
