import { useState, type FormEvent } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Check,
  CircleAlert,
  Clock3,
  KeyRound,
  LogOut,
  Mail,
  ShieldCheck,
  UserRound,
  Users,
} from 'lucide-react'
import { Button } from '../components/ui/button'
import { accountRequest } from './api'
import { useAuth } from './context'
import type { AccountProfile, AdminUser, LinkRequest, PlayerOption } from './types'
import { CatalogAdmin } from './CatalogAdmin'
import { ImportAdmin } from './ImportAdmin'
import { PublicationPanel } from './PublicationPanel'

type FormMode = 'login' | 'signup' | 'reset'
const colors = ['#DC4242', '#3B82F6', '#22A875', '#A78BFA', '#D19636', '#50AEB8']

export function AccountPage() {
  const auth = useAuth()
  const cache = useQueryClient()
  const [mode, setMode] = useState<FormMode>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const profile = useQuery({
    queryKey: ['private', 'profile', auth.session?.user.id],
    queryFn: () => accountRequest<AccountProfile>(auth.client!, '/auth/me'),
    enabled: !!auth.session && !!auth.client,
    retry: false,
    staleTime: 0,
    refetchInterval: 15_000,
    refetchOnWindowFocus: true,
  })

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (!auth.client || busy) return
    setBusy(true)
    setError(null)
    setMessage(null)
    const redirect = `${window.location.origin}/#account`
    try {
      if (mode === 'login') {
        const result = await auth.client.auth.signInWithPassword({ email, password })
        if (result.error)
          throw new Error('Não foi possível entrar. Confira os dados e a confirmação do e-mail.')
      } else if (mode === 'signup') {
        const result = await auth.client.auth.signUp({
          email,
          password,
          options: { emailRedirectTo: redirect },
        })
        if (result.error)
          throw new Error(
            'Não foi possível cadastrar. Verifique os dados e tente novamente mais tarde.',
          )
        setMessage(
          'Se o cadastro puder ser concluído, você receberá instruções no e-mail informado. Após confirmar, entre e aguarde aprovação.',
        )
      } else {
        const result = await auth.client.auth.resetPasswordForEmail(email, { redirectTo: redirect })
        if (result.error)
          throw new Error(
            'Não foi possível solicitar a recuperação agora. Tente novamente mais tarde.',
          )
        setMessage(
          'Se houver uma conta elegível para este e-mail, você receberá instruções de recuperação.',
        )
      }
      setPassword('')
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Não foi possível concluir.')
    } finally {
      setBusy(false)
    }
  }

  async function changePassword(event: FormEvent) {
    event.preventDefault()
    if (!auth.client || password.length < 12) return
    setBusy(true)
    setError(null)
    setMessage(null)
    try {
      const result = await auth.client.auth.updateUser({ password })
      if (result.error)
        throw new Error(
          'Não foi possível alterar a senha. Abra um link de recuperação válido ou entre novamente.',
        )
      setPassword('')
      auth.setRecovery(false)
      setMessage('Senha atualizada. Use a nova senha nos próximos acessos.')
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Não foi possível alterar a senha.')
    } finally {
      setBusy(false)
    }
  }

  async function signOut() {
    setBusy(true)
    try {
      const warning = await auth.logout()
      setMessage(warning ?? 'Sessão encerrada neste dispositivo.')
      setPassword('')
      setError(null)
    } catch {
      setError('Não foi possível concluir a saída. Tente novamente.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="account-layout">
      <section className="account-story">
        <span className="eyebrow">SEU ESPAÇO NO NQS+</span>
        <ShieldCheck size={38} />
        <h2>
          O lobby é nosso.
          <br />A sua conta é <em>só sua.</em>
        </h2>
        <p>
          Entre com seu e-mail, personalize o perfil e acompanhe a evolução do grupo em um ambiente
          reservado.
        </p>
        <ul>
          <li>
            <Mail size={18} /> E-mail confirmado
          </li>
          <li>
            <Users size={18} /> Aprovação pelo administrador
          </li>
          <li>
            <KeyRound size={18} /> Permissões verificadas no servidor
          </li>
        </ul>
        <a href="#overview" className="account-demo-link">
          Voltar à plataforma
        </a>
      </section>
      <section className="panel account-panel">
        <div className="panel-heading">
          <div>
            <h2>{auth.session ? 'Minha conta' : 'Acesse o seu lobby'}</h2>
            <p>
              {auth.session
                ? 'Identidade e acesso separados do perfil competitivo'
                : 'Uma conta para acompanhar cada evolução'}
            </p>
          </div>
          <UserRound size={21} className="muted" />
        </div>
        <div className="account-body">
          {message && (
            <p className="account-message" role="status">
              {message}
            </p>
          )}
          {(error || auth.configError) && (
            <p className="account-error" role="alert">
              {error ?? auth.configError}
            </p>
          )}
          {auth.initializing ? (
            <p role="status" className="muted">
              Verificando sessão...
            </p>
          ) : !auth.client ? (
            <div className="auth-setup">
              <CircleAlert size={27} />
              <h3>Supabase ainda não configurado</h3>
              <p>
                A integração de contas está preparada. Para ativar cadastro, login e recuperação,
                será necessário configurar um projeto Supabase de desenvolvimento no arquivo local{' '}
                <code>.env</code>.
              </p>
              <p>Nenhuma conta foi criada. A demonstração continua disponível separadamente.</p>
              <details>
                <summary>O que precisa ser configurado?</summary>
                <ul>
                  <li>URL do projeto e chave pública publishable</li>
                  <li>PostgreSQL com migrations e papel de aplicação</li>
                  <li>Confirmação de e-mail e URLs de retorno</li>
                </ul>
                <p>
                  As instruções completas estão em <code>docs/auth-setup.md</code>. Nunca use
                  service_role no navegador.
                </p>
              </details>
            </div>
          ) : auth.session ? (
            <>
              {profile.isPending ? (
                <p role="status">Carregando perfil...</p>
              ) : profile.isError ? (
                <div className="account-error" role="alert">
                  <p>{profile.error.message}</p>
                  <Button variant="outline" onClick={() => profile.refetch()}>
                    Tentar novamente
                  </Button>
                </div>
              ) : (
                profile.data && (
                  <>
                    <AccountStatus profile={profile.data} />
                    {profile.data.status !== 'BLOCKED' && (
                      <ProfileEditor
                        profile={profile.data}
                        onSaved={() =>
                          cache.invalidateQueries({ queryKey: ['private', 'profile'] })
                        }
                      />
                    )}
                    {profile.data.status === 'APPROVED' && <PlayerLinking profile={profile.data} />}
                    {profile.data.role === 'ADMIN' && profile.data.status === 'APPROVED' && (
                      <AdminAccounts userId={profile.data.user_id} />
                    )}
                  </>
                )
              )}
              <details className="password-details" open={auth.recovery || undefined}>
                <summary>{auth.recovery ? 'Defina sua nova senha' : 'Alterar senha'}</summary>
                <form className="account-form" onSubmit={changePassword}>
                  <label>
                    Nova senha
                    <input
                      aria-label="Nova senha"
                      type="password"
                      autoComplete="new-password"
                      required
                      minLength={12}
                      maxLength={128}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                    />
                  </label>
                  <small>
                    Use pelo menos 12 caracteres. A política do provedor também será aplicada.
                  </small>
                  <Button disabled={busy || password.length < 12} type="submit">
                    Salvar nova senha
                  </Button>
                </form>
              </details>
              <Button variant="outline" disabled={busy} onClick={signOut}>
                <LogOut size={16} /> Sair desta conta
              </Button>
            </>
          ) : (
            <>
              <div className="account-tabs" role="group" aria-label="Tipo de acesso">
                {(['login', 'signup', 'reset'] as const).map((value) => (
                  <button
                    key={value}
                    aria-pressed={mode === value}
                    onClick={() => {
                      setMode(value)
                      setError(null)
                      setMessage(null)
                      setPassword('')
                    }}
                  >
                    {value === 'login'
                      ? 'Entrar'
                      : value === 'signup'
                        ? 'Criar conta'
                        : 'Recuperar senha'}
                  </button>
                ))}
              </div>
              <form className="account-form" onSubmit={submit}>
                <label>
                  E-mail
                  <input
                    type="email"
                    name="email"
                    autoComplete="email"
                    required
                    maxLength={254}
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="seu@email.com"
                  />
                </label>
                {mode !== 'reset' && (
                  <label>
                    Senha
                    <input
                      type="password"
                      name="password"
                      aria-label="Senha"
                      required
                      minLength={mode === 'signup' ? 12 : 1}
                      maxLength={128}
                      autoComplete={mode === 'signup' ? 'new-password' : 'current-password'}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                    />
                    {mode === 'signup' && <small>Use pelo menos 12 caracteres.</small>}
                  </label>
                )}
                <Button disabled={busy} type="submit">
                  {busy
                    ? 'Aguarde...'
                    : mode === 'login'
                      ? 'Entrar na minha conta'
                      : mode === 'signup'
                        ? 'Solicitar cadastro'
                        : 'Enviar instruções'}
                </Button>
              </form>
              <p className="account-footnote">
                Uma conta confirmada começa aguardando aprovação. O cadastro não concede acesso
                administrativo nem vincula automaticamente um jogador.
              </p>
            </>
          )}
        </div>
      </section>
      {auth.session && profile.isSuccess && profile.data.status === 'APPROVED' && (
        <PublicationPanel userId={profile.data.user_id} admin={profile.data.role === 'ADMIN'} />
      )}
      {auth.session &&
        profile.isSuccess &&
        profile.data.role === 'ADMIN' &&
        profile.data.status === 'APPROVED' && (
          <>
            <CatalogAdmin userId={profile.data.user_id} />
            <ImportAdmin userId={profile.data.user_id} />
          </>
        )}
    </div>
  )
}

function AccountStatus({ profile }: { profile: AccountProfile }) {
  return (
    <div className={`account-status status-${profile.status.toLowerCase()}`}>
      <span className="account-avatar" style={{ backgroundColor: profile.avatar_color }}>
        {profile.display_name.slice(0, 2).toUpperCase()}
      </span>
      <div>
        <strong>{profile.display_name}</strong>
        <span>{profile.email}</span>
        <p>
          {profile.status === 'PENDING' ? (
            <>
              <Clock3 size={15} /> Aguardando aprovação
            </>
          ) : profile.status === 'BLOCKED' ? (
            <>
              <CircleAlert size={15} /> Conta bloqueada
            </>
          ) : (
            <>
              <Check size={15} /> {profile.role === 'ADMIN' ? 'Administrador' : 'Jogador aprovado'}
            </>
          )}
        </p>
      </div>
      <p>
        {profile.status === 'PENDING'
          ? 'O administrador precisa liberar o seu acesso.'
          : profile.status === 'BLOCKED'
            ? 'O acesso aos dados do grupo foi bloqueado pelo administrador.'
            : 'Sua identidade está confirmada. Os dados competitivos oficiais serão disponibilizados nas próximas fases.'}
      </p>
    </div>
  )
}

function ProfileEditor({
  profile,
  onSaved,
}: {
  profile: AccountProfile
  onSaved: () => Promise<unknown>
}) {
  const { client } = useAuth()
  const [name, setName] = useState(profile.display_name)
  const [color, setColor] = useState(profile.avatar_color)
  const [busy, setBusy] = useState(false)
  const [feedback, setFeedback] = useState<string | null>(null)
  async function save(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setFeedback(null)
    try {
      await accountRequest(client!, '/auth/me', {
        method: 'PATCH',
        body: JSON.stringify({ display_name: name, avatar_color: color }),
      })
      await onSaved()
      setFeedback('Perfil salvo.')
    } catch (error) {
      setFeedback(error instanceof Error ? error.message : 'Não foi possível salvar.')
    } finally {
      setBusy(false)
    }
  }
  return (
    <form className="account-form profile-editor" onSubmit={save}>
      <h3>Personalize seu perfil</h3>
      <label>
        Nome de exibição
        <input
          required
          minLength={2}
          maxLength={60}
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
      </label>
      <fieldset>
        <legend>Cor do avatar</legend>
        <div className="avatar-colors">
          {colors.map((value) => (
            <button
              type="button"
              key={value}
              aria-label={`Cor ${value}`}
              aria-pressed={color === value}
              onClick={() => setColor(value)}
              style={{ backgroundColor: value }}
            >
              {color === value && <Check size={17} />}
            </button>
          ))}
        </div>
      </fieldset>
      <Button variant="outline" disabled={busy} type="submit">
        Salvar perfil
      </Button>
      {feedback && <p role="status">{feedback}</p>}
      <small>
        Identificador da conta: <code>{profile.user_id}</code>
      </small>
    </form>
  )
}

function PlayerLinking({ profile }: { profile: AccountProfile }) {
  const { client } = useAuth()
  const cache = useQueryClient()
  const players = useQuery({
    queryKey: ['private', 'players', profile.user_id],
    queryFn: () => accountRequest<PlayerOption[]>(client!, '/players'),
    retry: false,
  })
  const requests = useQuery({
    queryKey: ['private', 'links', profile.user_id],
    queryFn: () => accountRequest<LinkRequest[]>(client!, '/auth/link-requests'),
    retry: false,
  })
  const [playerId, setPlayerId] = useState('')
  const [feedback, setFeedback] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  async function request(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    try {
      await accountRequest(client!, '/auth/link-requests', {
        method: 'POST',
        body: JSON.stringify({ player_id: playerId }),
      })
      await cache.invalidateQueries({ queryKey: ['private', 'links'] })
      setFeedback(
        'Solicitação enviada para aprovação. Nenhum vínculo foi aplicado automaticamente.',
      )
    } catch (error) {
      setFeedback(error instanceof Error ? error.message : 'Não foi possível solicitar.')
    } finally {
      setBusy(false)
    }
  }
  return (
    <section className="account-linking">
      <h3>Meu jogador competitivo</h3>
      {profile.player_id ? (
        <p>
          Vínculo aprovado pelo administrador. ID: <code>{profile.player_id}</code>
        </p>
      ) : players.isError ? (
        <p role="alert">{players.error.message}</p>
      ) : !players.data?.length ? (
        <p className="muted">
          Nenhum jogador competitivo cadastrado. Os jogadores da demonstração não podem ser
          vinculados a contas reais.
        </p>
      ) : (
        <form className="account-form" onSubmit={request}>
          <label>
            Jogador
            <select required value={playerId} onChange={(e) => setPlayerId(e.target.value)}>
              <option value="">Selecione um jogador</option>
              {players.data.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.display_name}
                </option>
              ))}
            </select>
          </label>
          <Button variant="outline" disabled={busy || !playerId}>
            Solicitar vínculo
          </Button>
        </form>
      )}
      {requests.data?.map((r) => (
        <p key={r.id} className="muted">
          Solicitação {r.id.slice(0, 8)} ·{' '}
          {r.status === 'PENDING' ? 'Pendente' : r.status === 'APPROVED' ? 'Aprovada' : 'Recusada'}
        </p>
      ))}
      {feedback && <p role="status">{feedback}</p>}
    </section>
  )
}

function AdminAccounts({ userId }: { userId: string }) {
  const { client } = useAuth()
  const cache = useQueryClient()
  const [offset, setOffset] = useState(0)
  const [feedback, setFeedback] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const users = useQuery({
    queryKey: ['private', 'admin-users', userId, offset],
    queryFn: () => accountRequest<AdminUser[]>(client!, `/admin/users?offset=${offset}`),
    retry: false,
    staleTime: 0,
  })
  const links = useQuery({
    queryKey: ['private', 'admin-links', userId],
    queryFn: () => accountRequest<LinkRequest[]>(client!, '/admin/link-requests'),
    retry: false,
    staleTime: 0,
  })
  async function act(path: string) {
    setBusy(true)
    setFeedback(null)
    try {
      await accountRequest(client!, path, { method: 'POST' })
      await cache.invalidateQueries({ queryKey: ['private'] })
      setFeedback('Alteração registrada em auditoria.')
    } catch (error) {
      setFeedback(error instanceof Error ? error.message : 'Não foi possível alterar.')
    } finally {
      setBusy(false)
    }
  }
  return (
    <section className="admin-accounts">
      <h3>
        <ShieldCheck size={18} /> Administração de acesso
      </h3>
      <p className="muted">Aprovar libera o acesso como jogador. Não promove a administrador.</p>
      {users.isError ? (
        <p role="alert">{users.error.message}</p>
      ) : (
        users.data?.map((user) => (
          <div className="admin-account-row" key={user.user_id}>
            <span>
              <strong>{user.display_name}</strong>
              <small>
                {user.status} · {user.role}
              </small>
            </span>
            {user.user_id !== userId && (
              <div>
                <Button
                  disabled={busy || user.status === 'APPROVED'}
                  variant="outline"
                  onClick={() => act(`/admin/users/${user.user_id}/approve`)}
                >
                  Aprovar
                </Button>
                <Button
                  disabled={busy || user.status === 'BLOCKED'}
                  variant="outline"
                  onClick={() => act(`/admin/users/${user.user_id}/block`)}
                >
                  Bloquear
                </Button>
              </div>
            )}
          </div>
        ))
      )}
      <div className="admin-pagination">
        <Button
          variant="ghost"
          disabled={offset === 0}
          onClick={() => setOffset(Math.max(0, offset - 50))}
        >
          Anterior
        </Button>
        <Button
          variant="ghost"
          disabled={!users.data || users.data.length < 50}
          onClick={() => setOffset(offset + 50)}
        >
          Próxima
        </Button>
      </div>
      <h3>Vínculos aguardando decisão</h3>
      {links.data?.length === 0 && <p className="muted">Nenhuma solicitação pendente.</p>}
      {links.data?.map((link) => (
        <div className="admin-account-row" key={link.id}>
          <span>
            <strong>Conta {link.user_id.slice(0, 8)}</strong>
            <small>Jogador {link.player_id}</small>
          </span>
          <div>
            <Button
              disabled={busy}
              variant="outline"
              onClick={() => act(`/admin/link-requests/${link.id}/approve`)}
            >
              Aprovar vínculo
            </Button>
            <Button
              disabled={busy}
              variant="outline"
              onClick={() => act(`/admin/link-requests/${link.id}/reject`)}
            >
              Recusar
            </Button>
          </div>
        </div>
      ))}
      {links.isError && <p role="alert">{links.error.message}</p>}
      {feedback && <p role="status">{feedback}</p>}
    </section>
  )
}
