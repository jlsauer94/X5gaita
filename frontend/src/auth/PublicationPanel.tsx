import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Button } from '../components/ui/button'
import { accountRequest } from './api'
import { useAuth } from './context'

interface Run {
  id: string
  matches: number
  formula_version: string
}
interface Published {
  publication_id: string | null
  run_id?: string
  snapshot: {
    catalogs: { players: Array<{ id: string; display_name: string }> }
    statistics: {
      matches: number
      players: Array<{
        player_id: string
        matches: number
        wins: number
        win_rate: number
        kda_aggregate: number
      }>
    }
  } | null
}

export function PublicationPanel({ userId, admin }: { userId: string; admin: boolean }) {
  const { client } = useAuth()
  const cache = useQueryClient()
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const published = useQuery({
    queryKey: ['private', 'publication', userId],
    queryFn: () => accountRequest<Published>(client!, '/publications/current'),
    retry: false,
  })
  const runs = useQuery({
    queryKey: ['private', 'runs', userId],
    queryFn: () => accountRequest<Run[]>(client!, '/admin/runs'),
    enabled: admin,
    retry: false,
  })
  async function act(path: string, body?: unknown) {
    setBusy(true)
    setMessage('')
    try {
      await accountRequest(client!, path, {
        method: 'POST',
        ...(body ? { body: JSON.stringify(body) } : {}),
      })
      await cache.invalidateQueries({ queryKey: ['private'] })
      setMessage('Operação concluída.')
    } catch (e) {
      setMessage(e instanceof Error ? e.message : 'Operação indisponível.')
    } finally {
      setBusy(false)
    }
  }
  function publish(run: Run, restore: boolean) {
    return act(`/admin/publication${restore ? '/restore' : ''}`, {
      run_id: run.id,
      expected_publication_id: published.data?.publication_id ?? null,
      reason,
    })
  }
  const snapshot = published.data?.snapshot
  const names = new Map(snapshot?.catalogs.players.map((p) => [p.id, p.display_name]))
  return (
    <section className="panel catalog-admin import-admin" aria-label="Publicação estatística">
      <div className="panel-heading">
        <div>
          <h2>Estatísticas publicadas</h2>
          <p>
            {snapshot
              ? `${snapshot.statistics.matches} partidas · publicação ${published.data?.publication_id?.slice(0, 8)}`
              : 'Nenhuma publicação disponível'}
          </p>
        </div>
        <Button variant="outline" onClick={() => published.refetch()}>
          Atualizar publicação
        </Button>
      </div>
      {published.isError && (
        <p role="alert" className="catalog-note">
          {published.error.message}
        </p>
      )}
      {snapshot && (
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Jogador</th>
                <th>Partidas</th>
                <th>Vitórias</th>
                <th>WR</th>
                <th>KDA agregado</th>
              </tr>
            </thead>
            <tbody>
              {snapshot.statistics.players.map((p) => (
                <tr key={p.player_id}>
                  <td>{names.get(p.player_id) ?? p.player_id}</td>
                  <td>{p.matches}</td>
                  <td>{p.wins}</td>
                  <td>{p.win_rate.toFixed(1)}%</td>
                  <td>{p.kda_aggregate.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {admin && (
        <div className="catalog-editor">
          <h3>Motor estatístico</h3>
          <p>
            Processar prepara uma execução privada. Publicar troca o snapshot visível ao grupo e
            bloqueia a reversão dos lotes utilizados. Restaurar reativa uma execução anteriormente
            publicada, com os cadastros históricos.
          </p>
          <Button disabled={busy} onClick={() => act('/admin/runs')}>
            Processar partidas confirmadas
          </Button>
          <label>
            Motivo da publicação ou restauração
            <textarea value={reason} onChange={(e) => setReason(e.target.value)} maxLength={500} />
          </label>
          {runs.isError && <p role="alert">{runs.error.message}</p>}
          {runs.data?.map((run) => (
            <div className="admin-account-row" key={run.id}>
              <span>
                {run.id.slice(0, 8)} · {run.matches} partidas<small>{run.formula_version}</small>
              </span>
              <div>
                <Button
                  disabled={busy || !published.isSuccess || reason.trim().length < 10}
                  onClick={() => publish(run, false)}
                >
                  Publicar
                </Button>
                <Button
                  variant="outline"
                  disabled={busy || !published.isSuccess || reason.trim().length < 10}
                  onClick={() => publish(run, true)}
                >
                  Restaurar
                </Button>
              </div>
            </div>
          ))}
          {message && <p role="status">{message}</p>}
        </div>
      )}
    </section>
  )
}
