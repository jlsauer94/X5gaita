import { useState, type FormEvent } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Plus, Pencil, RefreshCw } from 'lucide-react'
import { Button } from '../components/ui/button'
import { accountRequest } from './api'
import { useAuth } from './context'

type Kind = 'players' | 'heroes' | 'aliases' | 'steam-accounts' | 'matches' | 'audit'
interface Row {
  id: string
  active: boolean
  revision: number
  display_name?: string
  player_id?: string | null
  hero_id?: string | null
  account_id?: string
  external_id?: number | null
  attribute?: string
  started_at?: string | null
  duration_seconds?: number | null
  winner?: string | null
  notes?: string
  action?: string
  created_at?: string
  actor_id?: string
  subject_id?: string
  before_values?: unknown
  after_values?: unknown
}
const labels: Record<Kind, string> = {
  players: 'Jogadores',
  heroes: 'Heróis',
  aliases: 'Aliases',
  'steam-accounts': 'Contas Steam',
  matches: 'Partidas',
  audit: 'Auditoria',
}

export function CatalogAdmin({ userId }: { userId: string }) {
  const { client } = useAuth()
  const cache = useQueryClient()
  const [kind, setKind] = useState<Kind>('players')
  const [offset, setOffset] = useState(0)
  const [search, setSearch] = useState('')
  const [editing, setEditing] = useState<Row | null | undefined>(undefined)
  const rows = useQuery({
    queryKey: ['private', 'catalog', userId, kind, offset, search],
    queryFn: () =>
      accountRequest<Row[]>(
        client!,
        kind === 'audit'
          ? `/admin/audit?offset=${offset}`
          : `/admin/catalog/${kind}?offset=${offset}&search=${encodeURIComponent(search)}`,
      ),
    retry: false,
    staleTime: 0,
  })
  return (
    <section className="panel catalog-admin">
      <div className="panel-heading">
        <div>
          <h2>Cadastros do grupo</h2>
          <p>Registros reais, separados da demonstração</p>
        </div>
        <Button variant="outline" onClick={() => rows.refetch()}>
          <RefreshCw size={15} /> Atualizar
        </Button>
      </div>
      <div className="catalog-tabs" aria-label="Cadastros administrativos">
        {(Object.keys(labels) as Kind[]).map((value) => (
          <button
            key={value}
            aria-pressed={kind === value}
            onClick={() => {
              setKind(value)
              setOffset(0)
              setSearch('')
              setEditing(undefined)
            }}
          >
            {labels[value]}
          </button>
        ))}
      </div>
      <div className="catalog-tools">
        {kind !== 'audit' && (
          <>
            <label>
              Buscar registro
              <input
                aria-label="Buscar cadastro"
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value)
                  setOffset(0)
                }}
              />
            </label>
            <Button onClick={() => setEditing(null)}>
              <Plus size={16} /> Novo registro
            </Button>
          </>
        )}
      </div>
      {kind === 'matches' && (
        <p className="catalog-note">
          Partidas são rascunhos privados de metadados. Não geram estatísticas nem publicação.
          Importação e validação das dez participações entram na próxima fase.
        </p>
      )}
      {editing !== undefined && kind !== 'audit' && (
        <Editor
          key={`${kind}-${editing?.id ?? 'new'}-${editing?.revision ?? 0}`}
          kind={kind}
          row={editing}
          close={() => setEditing(undefined)}
          saved={async () => {
            await cache.invalidateQueries({ queryKey: ['private'] })
            setEditing(undefined)
          }}
        />
      )}
      {rows.isPending ? (
        <p className="empty-inline" role="status">
          Carregando cadastros...
        </p>
      ) : rows.isError ? (
        <p className="account-error" role="alert">
          {rows.error.message}
        </p>
      ) : rows.data?.length === 0 ? (
        <p className="empty-inline">Nenhum registro encontrado.</p>
      ) : (
        <div className="catalog-rows">
          {rows.data?.map((row) =>
            kind === 'audit' ? (
              <details className="catalog-audit" key={row.id}>
                <summary>
                  {row.action} · {row.created_at}
                </summary>
                <p>
                  Responsável: {row.actor_id ?? 'Operador local'} · Registro: {row.subject_id}
                </p>
                <pre>
                  {JSON.stringify({ anterior: row.before_values, novo: row.after_values }, null, 2)}
                </pre>
              </details>
            ) : (
              <div className="admin-account-row" key={row.id}>
                <span>
                  <strong>{row.display_name ?? `Steam ${row.account_id}`}</strong>
                  <small>
                    {row.active ? 'Ativo' : 'Arquivado'} · Revisão {row.revision}
                    {kind === 'aliases' ? ` · Destino ${row.player_id ?? row.hero_id}` : ''}
                  </small>
                </span>
                <Button variant="outline" onClick={() => setEditing(row)}>
                  <Pencil size={14} /> Editar
                </Button>
              </div>
            ),
          )}
        </div>
      )}
      <div className="pagination">
        <span>Página {Math.floor(offset / 50) + 1}</span>
        <div>
          <Button variant="outline" disabled={offset === 0} onClick={() => setOffset(offset - 50)}>
            Anterior
          </Button>
          <Button
            variant="outline"
            disabled={!rows.data || rows.data.length < 50}
            onClick={() => setOffset(offset + 50)}
          >
            Próxima
          </Button>
        </div>
      </div>
    </section>
  )
}

function Editor({
  kind,
  row,
  close,
  saved,
}: {
  kind: Exclude<Kind, 'audit'>
  row: Row | null
  close: () => void
  saved: () => Promise<void>
}) {
  const { client } = useAuth()
  const [name, setName] = useState(row?.display_name ?? '')
  const [active, setActive] = useState(row?.active ?? true)
  const [attribute, setAttribute] = useState(row?.attribute ?? 'Desconhecido')
  const [externalId, setExternalId] = useState(String(row?.external_id ?? ''))
  const [targetKind, setTargetKind] = useState(row?.hero_id ? 'heroes' : 'players')
  const [targetId, setTargetId] = useState(row?.hero_id ?? row?.player_id ?? '')
  const [accountId, setAccountId] = useState(row?.account_id ?? '')
  const [startedAt, setStartedAt] = useState(row?.started_at ?? '')
  const [seconds, setSeconds] = useState(String(row?.duration_seconds ?? ''))
  const [winner, setWinner] = useState(row?.winner ?? '')
  const [notes, setNotes] = useState(row?.notes ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const targets = useQuery({
    queryKey: ['private', 'catalog-options', kind === 'aliases' ? targetKind : 'players'],
    queryFn: () =>
      accountRequest<Row[]>(
        client!,
        `/admin/catalog/${kind === 'aliases' ? targetKind : 'players'}?limit=200`,
      ),
    enabled: kind === 'aliases' || kind === 'steam-accounts',
    retry: false,
    staleTime: 0,
  })
  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError(null)
    const body: Record<string, unknown> = {
      kind,
      active,
      ...(row ? { expected_revision: row.revision } : {}),
    }
    if (kind !== 'steam-accounts') body.display_name = name
    if (kind === 'heroes')
      Object.assign(body, { attribute, external_id: externalId ? Number(externalId) : null })
    if (kind === 'aliases') Object.assign(body, { target_kind: targetKind, target_id: targetId })
    if (kind === 'steam-accounts')
      Object.assign(body, { player_id: targetId, account_id: accountId })
    if (kind === 'matches')
      Object.assign(body, {
        started_at: startedAt || null,
        duration_seconds: seconds ? Number(seconds) : null,
        winner: winner || null,
        notes,
      })
    try {
      await accountRequest(client!, row ? `/admin/catalog/${row.id}` : '/admin/catalog', {
        method: row ? 'PATCH' : 'POST',
        body: JSON.stringify(body),
      })
      await saved()
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Não foi possível salvar.')
    } finally {
      setBusy(false)
    }
  }
  return (
    <form className="account-form catalog-editor" onSubmit={submit}>
      <h3>
        {row ? 'Editar registro' : 'Novo registro'} · {labels[kind]}
      </h3>
      {kind !== 'steam-accounts' && (
        <label>
          Nome
          <input
            required
            minLength={kind === 'aliases' ? 1 : 2}
            maxLength={60}
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </label>
      )}
      {kind === 'heroes' && (
        <>
          <label>
            Atributo
            <select value={attribute} onChange={(e) => setAttribute(e.target.value)}>
              {['Desconhecido', 'Força', 'Agilidade', 'Inteligência', 'Universal'].map((value) => (
                <option key={value}>{value}</option>
              ))}
            </select>
          </label>
          <label>
            ID do herói no Dota (opcional)
            <input
              type="number"
              min={1}
              step={1}
              value={externalId}
              onChange={(e) => setExternalId(e.target.value)}
            />
          </label>
        </>
      )}
      {kind === 'aliases' && (
        <label>
          Tipo de destino
          <select
            value={targetKind}
            onChange={(e) => {
              setTargetKind(e.target.value)
              setTargetId('')
            }}
          >
            <option value="players">Jogador</option>
            <option value="heroes">Herói</option>
          </select>
        </label>
      )}
      {(kind === 'aliases' || kind === 'steam-accounts') && (
        <label>
          Destino
          <select required value={targetId} onChange={(e) => setTargetId(e.target.value)}>
            <option value="">Selecione</option>
            {targets.data?.map((t) => (
              <option value={t.id} key={t.id}>
                {t.display_name}
                {!t.active ? ' (arquivado)' : ''}
              </option>
            ))}
          </select>
          {targets.isError && <small role="alert">{targets.error.message}</small>}
        </label>
      )}
      {kind === 'steam-accounts' && (
        <label>
          Steam Account ID
          <input
            required
            inputMode="numeric"
            pattern="[1-9][0-9]{0,9}"
            maxLength={10}
            value={accountId}
            onChange={(e) => setAccountId(e.target.value)}
          />
        </label>
      )}
      {kind === 'matches' && (
        <>
          <label>
            Data UTC ou com fuso (opcional)
            <input
              placeholder="2026-12-01T20:00:00-04:00"
              value={startedAt}
              onChange={(e) => setStartedAt(e.target.value)}
            />
          </label>
          <label>
            Duração em segundos (opcional)
            <input
              type="number"
              min={1}
              step={1}
              value={seconds}
              onChange={(e) => setSeconds(e.target.value)}
            />
          </label>
          <label>
            Vencedor
            <select value={winner} onChange={(e) => setWinner(e.target.value)}>
              <option value="">Desconhecido</option>
              <option value="radiant">Radiant</option>
              <option value="dire">Dire</option>
            </select>
          </label>
          <label>
            Observações
            <textarea maxLength={1000} value={notes} onChange={(e) => setNotes(e.target.value)} />
          </label>
        </>
      )}
      <label className="catalog-active">
        <input type="checkbox" checked={active} onChange={(e) => setActive(e.target.checked)} />{' '}
        Registro ativo (desmarque para arquivar)
      </label>
      <p className="muted">
        O arquivamento preserva vínculos, identificadores e histórico. Não apaga dados.
      </p>
      {error && (
        <p role="alert" className="account-error">
          {error}
        </p>
      )}
      <div className="catalog-actions">
        <Button disabled={busy} type="submit">
          Salvar registro
        </Button>
        <Button disabled={busy} type="button" variant="outline" onClick={close}>
          Cancelar
        </Button>
      </div>
    </form>
  )
}
