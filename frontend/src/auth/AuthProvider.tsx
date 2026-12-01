import { useEffect, useState, type ReactNode } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import type { Session, SupabaseClient } from '@supabase/supabase-js'
import { AuthContext } from './context'
import { accountRequest } from './api'
import type { AuthConfig } from './types'

async function getConfig(): Promise<AuthConfig> {
  const response = await fetch('/api/v1/auth/config', { cache: 'no-store' })
  if (!response.ok) throw new Error('Não foi possível verificar a configuração de contas.')
  return response.json() as Promise<AuthConfig>
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const config = useQuery({ queryKey: ['auth-config'], queryFn: getConfig, retry: 1 })
  const [client, setClient] = useState<SupabaseClient | null>(null)
  const [session, setSession] = useState<Session | null>(null)
  const [initializing, setInitializing] = useState(true)
  const [recovery, setRecovery] = useState(false)
  const [initializationError, setInitializationError] = useState<string | null>(null)

  useEffect(() => {
    if (!config.data?.enabled || !config.data.supabase_url || !config.data.publishable_key) {
      return
    }
    const url = config.data.supabase_url
    const key = config.data.publishable_key
    let active = true
    let dispose: (() => void) | undefined
    void import('@supabase/supabase-js')
      .then(({ createClient }) => {
        if (!active) return
        const supabase = createClient(url, key, {
          auth: {
            flowType: 'pkce',
            persistSession: true,
            autoRefreshToken: true,
            detectSessionInUrl: true,
            storageKey: 'nqs-auth-session',
          },
        })
        setClient(supabase)
        supabase.auth
          .getSession()
          .then(({ data, error }) => {
            if (active) {
              setSession(error ? null : data.session)
              setInitializing(false)
            }
          })
          .catch(() => {
            if (active) setInitializing(false)
          })
        const {
          data: { subscription },
        } = supabase.auth.onAuthStateChange((event, next) => {
          if (!active) return
          setSession(next)
          if (event === 'PASSWORD_RECOVERY') {
            setRecovery(true)
            window.location.hash = 'account'
          }
          // The callback stays synchronous: awaiting auth methods here can deadlock the SDK lock.
          if (event === 'SIGNED_OUT') {
            setRecovery(false)
            queryClient.removeQueries({ predicate: (q) => q.queryKey[0] === 'private' })
          }
        })
        dispose = () => {
          subscription.unsubscribe()
          supabase.auth.stopAutoRefresh()
        }
      })
      .catch(() => {
        if (active) {
          setInitializing(false)
          setInitializationError('Não foi possível iniciar a integração de contas.')
        }
      })
    return () => {
      active = false
      dispose?.()
    }
  }, [config.data, config.isPending, queryClient])

  async function logout(): Promise<string | null> {
    if (!client) return null
    let message: string | null = null
    try {
      await accountRequest<void>(client, '/auth/logout', { method: 'POST' })
    } catch {
      message =
        'A sessão local será encerrada, mas a revogação no servidor não pôde ser confirmada.'
    }
    try {
      const { error } = await client.auth.signOut({ scope: 'local' })
      if (error) message = 'Não foi possível confirmar o encerramento da sessão no provedor.'
    } catch {
      message = 'Não foi possível confirmar o encerramento da sessão no provedor. Tente novamente.'
    }
    try {
      localStorage.removeItem('nqs-auth-session')
      localStorage.removeItem('nqs-auth-session-code-verifier')
    } catch {
      message = 'O navegador impediu a limpeza do armazenamento da sessão.'
    }
    setSession(null)
    setRecovery(false)
    await queryClient.cancelQueries({ predicate: (q) => q.queryKey[0] === 'private' })
    queryClient.removeQueries({ predicate: (q) => q.queryKey[0] === 'private' })
    return message
  }

  return (
    <AuthContext.Provider
      value={{
        client,
        session,
        initializing: config.isPending || (config.data?.enabled === true && initializing),
        configError: config.error?.message ?? initializationError,
        recovery,
        setRecovery,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}
