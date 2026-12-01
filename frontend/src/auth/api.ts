import type { SupabaseClient } from '@supabase/supabase-js'

async function accountResponse(
  client: SupabaseClient,
  path: string,
  options: RequestInit = {},
): Promise<Response> {
  const { data, error } = await client.auth.getSession()
  if (error || !data.session) throw new Error('Sessão encerrada. Entre novamente.')
  const response = await fetch(`/api/v1${path}`, {
    ...options,
    cache: 'no-store',
    signal: options.signal ?? AbortSignal.timeout(15_000),
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
      Authorization: `Bearer ${data.session.access_token}`,
    },
  })
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { detail?: unknown } | null
    throw new Error(
      typeof body?.detail === 'string'
        ? body.detail
        : 'Não foi possível concluir a operação. Tente novamente.',
    )
  }
  return response
}

export async function accountRequest<T>(
  client: SupabaseClient,
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await accountResponse(client, path, options)
  return response.status === 204 ? (undefined as T) : (response.json() as Promise<T>)
}

export async function accountDownload(
  client: SupabaseClient,
  path: string,
  filename: string,
): Promise<void> {
  const response = await accountResponse(client, path)
  const url = URL.createObjectURL(await response.blob())
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
