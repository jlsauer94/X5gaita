import { useState, type FormEvent } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Button } from '../components/ui/button'
import { accountDownload, accountRequest } from './api'
import { useAuth } from './context'

interface CatalogRow {
  id: string
  display_name: string
  active: boolean
}
interface RecordPreview {
  index: number
  labels: { players: Record<string, string>; heroes: Record<string, string> }
  payload: {
    external_id: string | null
    started_at: string
    winner: string
    participants: Array<{
      player_id: string
      hero_id: string
      side: string
      kills: number
      deaths: number
      assists: number
      net_worth: number
    }>
  }
  coverage: { bans: boolean; draft: boolean; advanced: Record<string, number> }
}
interface Batch {
  id: string
  source: string
  status: string
  revision: number
  created_at: string
  source_sha256: string
  rollback_reason: string | null
  report?: {
    digest: string
    records: RecordPreview[]
    errors: Array<{ index: number; messages: string[] }>
    warnings: Array<{ index: number; candidates: string[] }>
  }
}
interface Inspection {
  sheets: Array<{
    name: string
    columns: string[]
    rows: number
    sample: Record<string, unknown>[]
  }>
  fields: string[]
}
const path = '/admin/imports'
const xlsxHeaders = {
  'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
}

export function ImportAdmin({ userId }: { userId: string }) {
  const { client } = useAuth()
  const [mode, setMode] = useState<'manual' | 'excel'>('manual')
  const [file, setFile] = useState<File | null>(null)
  const [inspection, setInspection] = useState<Inspection | null>(null)
  const [mapping, setMapping] = useState<Record<string, string>>({})
  const [timezone, setTimezone] = useState('America/Cuiaba')
  const [batch, setBatch] = useState<Batch | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [reason, setReason] = useState('')
  const [acknowledged, setAcknowledged] = useState(false)
  const [offset, setOffset] = useState(0)
  const history = useQuery({
    queryKey: ['private', 'imports', userId, offset],
    queryFn: () => accountRequest<Batch[]>(client!, `${path}?offset=${offset}`),
    retry: false,
  })
  async function run(action: () => Promise<void>) {
    setBusy(true)
    setError('')
    try {
      await action()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Operação indisponível.')
    } finally {
      setBusy(false)
    }
  }
  function show(value: Batch) {
    setBatch(value)
    setReason('')
    setAcknowledged(false)
  }
  async function upload() {
    if (!file) return
    const query = new URLSearchParams({ timezone, mapping: JSON.stringify(mapping) })
    show(
      await accountRequest<Batch>(client!, `${path}/excel?${query}`, {
        method: 'POST',
        headers: xlsxHeaders,
        body: file,
      }),
    )
    await history.refetch()
  }
  async function mutate(action: string) {
    if (!batch?.report) return
    show(
      await accountRequest<Batch>(client!, `${path}/${batch.id}/${action}`, {
        method: 'POST',
        body: JSON.stringify({
          expected_revision: batch.revision,
          ...(action === 'confirm'
            ? {
                report_digest: batch.report.digest,
                acknowledged: acknowledged ? batch.report.warnings.map((w) => w.index) : [],
                reason,
              }
            : {}),
          ...(action === 'rollback' ? { reason } : {}),
        }),
      }),
    )
    await history.refetch()
  }
  return (
    <section className="panel catalog-admin import-admin" aria-label="Importação de partidas">
      <div className="panel-heading">
        <div>
          <h2>Importar partidas</h2>
          <p>Prévia privada · confirmação e histórico por lote</p>
        </div>
        <Button
          variant="outline"
          disabled={busy}
          onClick={() =>
            run(() => accountDownload(client!, `${path}/template`, 'nqs-importacao.xlsx'))
          }
        >
          Baixar modelo Excel
        </Button>
      </div>
      <p className="catalog-note">
        Somente partidas 5 × 5. Cadastre jogadores, heróis e aliases antes de importar. Dados
        confirmados aguardam o motor de publicação; ainda não alteram rankings.
      </p>
      <div className="catalog-tabs">
        <button aria-pressed={mode === 'manual'} onClick={() => setMode('manual')}>
          Lançamento manual
        </button>
        <button aria-pressed={mode === 'excel'} onClick={() => setMode('excel')}>
          Planilha Excel
        </button>
      </div>
      <div className="catalog-editor">
        <label>
          Fuso da origem (IANA)
          <input value={timezone} onChange={(e) => setTimezone(e.target.value)} required />
        </label>
        {mode === 'manual' ? (
          <ManualForm
            userId={userId}
            busy={busy}
            submit={(raw) =>
              run(async () => {
                show(
                  await accountRequest<Batch>(client!, `${path}/manual`, {
                    method: 'POST',
                    body: JSON.stringify({ timezone, matches: [raw] }),
                  }),
                )
                await history.refetch()
              })
            }
          />
        ) : (
          <>
            <label
              className="import-drop"
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault()
                setFile(e.dataTransfer.files[0] ?? null)
                setInspection(null)
                setMapping({})
              }}
            >
              Selecione ou arraste um XLSX (até 2 MiB)
              <input
                type="file"
                accept=".xlsx"
                onChange={(e) => {
                  setFile(e.target.files?.[0] ?? null)
                  setInspection(null)
                  setMapping({})
                }}
              />
            </label>
            {file && (
              <p>
                {file.name} · {(file.size / 1024).toFixed(1)} KiB
              </p>
            )}
            <Button
              variant="outline"
              disabled={busy || !file || file.size > 2097152}
              onClick={() =>
                run(async () => {
                  setInspection(
                    await accountRequest<Inspection>(client!, `${path}/inspect`, {
                      method: 'POST',
                      headers: xlsxHeaders,
                      body: file!,
                    }),
                  )
                })
              }
            >
              Inspecionar colunas
            </Button>
            {inspection && (
              <>
                <p>
                  As abas recomendadas são PARTIDAS, JOGADORES e DRAFT. Para uma aba única, ajuste o
                  mapeamento. Datas sem horário e valores ausentes obrigatórios geram erro.
                </p>
                {inspection.sheets.map((sheet) => (
                  <details key={sheet.name}>
                    <summary>
                      {sheet.name} · {sheet.rows} linhas
                    </summary>
                    <pre>{JSON.stringify(sheet.sample, null, 2)}</pre>
                  </details>
                ))}
                {inspection.sheets.length === 1 && (
                  <div className="catalog-form-grid">
                    {inspection.fields.map((field) => (
                      <label key={field}>
                        {field}
                        <select
                          aria-label={`Coluna ${field}`}
                          value={mapping[field] ?? ''}
                          onChange={(e) =>
                            setMapping((old) => {
                              const next = { ...old }
                              if (e.target.value) next[field] = e.target.value
                              else delete next[field]
                              return next
                            })
                          }
                        >
                          <option value="">Automático / ausente</option>
                          {inspection.sheets[0].columns.map((column) => (
                            <option key={column}>{column}</option>
                          ))}
                        </select>
                      </label>
                    ))}
                  </div>
                )}
                <Button disabled={busy} onClick={() => run(upload)}>
                  Gerar prévia da planilha
                </Button>
              </>
            )}
          </>
        )}
      </div>
      {error && (
        <p className="catalog-note" role="alert">
          {error}
        </p>
      )}
      {batch?.report && (
        <div className="catalog-editor" aria-label="Prévia do lote">
          <h3>
            Lote {batch.id.slice(0, 8)} · {batch.status}
          </h3>
          <p>
            Revisão {batch.revision} · {batch.report.records.length} partidas válidas ·{' '}
            {batch.report.errors.length} erros
          </p>
          {batch.report.errors.map((issue) => (
            <p role="alert" key={issue.index}>
              Partida {issue.index + 1}: {issue.messages.join(' · ')}
            </p>
          ))}
          {batch.report.warnings.map((w) => (
            <p key={w.index}>
              Possível duplicata na partida {w.index + 1}. Candidatas: {w.candidates.join(', ')}
            </p>
          ))}
          {batch.report.records.map((record) => (
            <details key={record.index}>
              <summary>
                Partida {record.index + 1} · {record.payload.external_id ?? 'Sem ID externo'} ·{' '}
                {record.payload.started_at} · vencedor {record.payload.winner}
              </summary>
              <p>
                Bans completos: {record.coverage.bans ? 'sim' : 'não'} · Draft informado:{' '}
                {record.coverage.draft ? 'sim' : 'não'}
              </p>
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Jogador</th>
                      <th>Herói</th>
                      <th>Lado</th>
                      <th>K / D / A</th>
                      <th>Patrimônio</th>
                    </tr>
                  </thead>
                  <tbody>
                    {record.payload.participants.map((p) => (
                      <tr key={p.player_id}>
                        <td>{record.labels.players[p.player_id] ?? p.player_id}</td>
                        <td>{record.labels.heroes[p.hero_id] ?? p.hero_id}</td>
                        <td>{p.side}</td>
                        <td>
                          {p.kills} / {p.deaths} / {p.assists}
                        </td>
                        <td>{p.net_worth}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p>
                Cobertura avançada:{' '}
                {Object.entries(record.coverage.advanced)
                  .map(([k, v]) => `${k} ${(v * 100).toFixed(0)}%`)
                  .join(' · ')}
              </p>
            </details>
          ))}
          <details>
            <summary>SHA-256 do original</summary>
            <code>{batch.source_sha256}</code>
          </details>
          {(batch.report.warnings.length > 0 || batch.status === 'CONFIRMED') && (
            <label>
              Justificativa (mínimo dez caracteres)
              <textarea
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                maxLength={500}
              />
            </label>
          )}
          {batch.report.warnings.length > 0 && batch.status === 'PREVIEW' && (
            <label className="catalog-active">
              <input
                type="checkbox"
                checked={acknowledged}
                onChange={(e) => setAcknowledged(e.target.checked)}
              />
              Revisei as candidatas e confirmo que são partidas distintas.
            </label>
          )}
          <div className="catalog-actions">
            <Button
              variant="outline"
              disabled={busy}
              onClick={() =>
                run(() =>
                  accountDownload(
                    client!,
                    `${path}/${batch.id}/original`,
                    `original.${batch.source === 'xlsx' ? 'xlsx' : 'json'}`,
                  ),
                )
              }
            >
              Baixar original
            </Button>
            {batch.status === 'PREVIEW' && (
              <>
                <Button
                  variant="outline"
                  disabled={busy}
                  onClick={() => run(() => mutate('revalidate'))}
                >
                  Revalidar prévia
                </Button>
                <Button
                  disabled={
                    busy ||
                    batch.report.errors.length > 0 ||
                    (batch.report.warnings.length > 0 &&
                      (!acknowledged || reason.trim().length < 10))
                  }
                  onClick={() => run(() => mutate('confirm'))}
                >
                  Confirmar lote revisado
                </Button>
              </>
            )}
            {batch.status === 'CONFIRMED' && (
              <Button
                variant="outline"
                disabled={busy || reason.trim().length < 10}
                onClick={() => run(() => mutate('rollback'))}
              >
                Reverter lote e preservar histórico
              </Button>
            )}
          </div>
          {batch.rollback_reason && <p>Revertido: {batch.rollback_reason}</p>}
        </div>
      )}
      <div className="catalog-rows">
        <h3>Histórico de importações</h3>
        {history.isError && <p role="alert">{history.error.message}</p>}
        {history.data?.length === 0 && <p>Nenhum lote importado.</p>}
        {history.data?.map((row) => (
          <div className="admin-account-row" key={row.id}>
            <span>
              {row.source.toUpperCase()} · {row.status}
              <small>{new Date(row.created_at).toLocaleString('pt-BR')}</small>
            </span>
            <Button
              variant="outline"
              disabled={busy}
              onClick={() =>
                run(async () => show(await accountRequest<Batch>(client!, `${path}/${row.id}`)))
              }
            >
              Abrir lote {row.id.slice(0, 8)}
            </Button>
          </div>
        ))}
        <div className="catalog-actions">
          <Button
            variant="ghost"
            disabled={offset === 0}
            onClick={() => setOffset(Math.max(0, offset - 50))}
          >
            Lotes anteriores
          </Button>
          <Button
            variant="ghost"
            disabled={!history.data || history.data.length < 50}
            onClick={() => setOffset(offset + 50)}
          >
            Mais lotes
          </Button>
        </div>
      </div>
    </section>
  )
}

function ManualForm({
  userId,
  busy,
  submit,
}: {
  userId: string
  busy: boolean
  submit: (raw: unknown) => Promise<void>
}) {
  const { client } = useAuth()
  const catalogs = useQuery({
    queryKey: ['private', 'import-selectors', userId],
    queryFn: async () => {
      async function all(kind: string) {
        const result: CatalogRow[] = []
        for (let offset = 0; ; offset += 200) {
          const page = await accountRequest<CatalogRow[]>(
            client!,
            `/admin/catalog/${kind}?limit=200&offset=${offset}`,
          )
          result.push(...page.filter((r) => r.active))
          if (page.length < 200) return result
        }
      }
      const [players, heroes] = await Promise.all([all('players'), all('heroes')])
      return { players, heroes }
    },
    retry: false,
  })
  async function send(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    const number = (key: string) => (form.get(key) === '' ? null : Number(form.get(key)))
    await submit({
      external_id: form.get('external_id') || null,
      namespace: 'nqs',
      started_at: form.get('started_at'),
      duration_seconds: number('duration_seconds'),
      winner: form.get('winner'),
      notes: form.get('notes') || '',
      participants: Array.from({ length: 10 }, (_, i) => ({
        player_id: form.get(`player${i}`),
        hero_id: form.get(`hero${i}`),
        side: i < 5 ? 'radiant' : 'dire',
        kills: number(`kills${i}`),
        deaths: number(`deaths${i}`),
        assists: number(`assists${i}`),
        net_worth: number(`net_worth${i}`),
      })),
    })
  }
  return (
    <form onSubmit={send}>
      <div className="catalog-form-grid">
        <label>
          ID interno (opcional)
          <input name="external_id" maxLength={80} />
        </label>
        <label>
          Início no fuso da origem
          <input name="started_at" type="datetime-local" required step="1" />
        </label>
        <label>
          Duração em segundos
          <input name="duration_seconds" type="number" min="1" max="86400" required />
        </label>
        <label>
          Vencedor
          <select name="winner" aria-label="Vencedor" required>
            <option value="">Selecione</option>
            <option value="radiant">Radiant</option>
            <option value="dire">Dire</option>
          </select>
        </label>
      </div>
      <p>
        As primeiras cinco linhas são Radiant; as demais, Dire. Bans e estatísticas avançadas ficam
        desconhecidos no lançamento básico.
      </p>
      {catalogs.isError && <p role="alert">{catalogs.error.message}</p>}
      <div className="table-scroll">
        <table className="import-manual">
          <thead>
            <tr>
              <th>Lado</th>
              <th>Jogador</th>
              <th>Herói</th>
              <th>K</th>
              <th>D</th>
              <th>A</th>
              <th>Patrimônio</th>
            </tr>
          </thead>
          <tbody>
            {Array.from({ length: 10 }, (_, i) => (
              <tr key={i}>
                <td>
                  {i < 5 ? 'Radiant' : 'Dire'} {(i % 5) + 1}
                </td>
                <td>
                  <select name={`player${i}`} aria-label={`Jogador ${i + 1}`} required>
                    <option value="">Selecione</option>
                    {catalogs.data?.players.map((p) => (
                      <option value={p.id} key={p.id}>
                        {p.display_name}
                      </option>
                    ))}
                  </select>
                </td>
                <td>
                  <select name={`hero${i}`} aria-label={`Herói ${i + 1}`} required>
                    <option value="">Selecione</option>
                    {catalogs.data?.heroes.map((h) => (
                      <option value={h.id} key={h.id}>
                        {h.display_name}
                      </option>
                    ))}
                  </select>
                </td>
                {['kills', 'deaths', 'assists', 'net_worth'].map((field) => (
                  <td key={field}>
                    <input
                      type="number"
                      name={`${field}${i}`}
                      aria-label={`${field} ${i + 1}`}
                      min="0"
                      step="1"
                      required
                    />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <label>
        Observações
        <textarea name="notes" maxLength={1000} />
      </label>
      <Button disabled={busy || !catalogs.isSuccess}>Gerar prévia manual</Button>
    </form>
  )
}
