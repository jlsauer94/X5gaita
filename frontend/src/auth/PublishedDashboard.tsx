import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Activity, Database, ShieldCheck, Swords, Trophy, Users } from 'lucide-react'
import type { SupabaseClient } from '@supabase/supabase-js'
import { date } from '../lib'
import { Button } from '../components/ui/button'
import { accountDownload, accountRequest } from './api'

interface PublishedSnapshot {
  publication_id: string | null
  snapshot: {
    formula_version: string
    catalogs: {
      players: Array<{ id: string; display_name: string }>
      heroes: Array<{ id: string; name: string }>
    }
    matches: Array<{
      id: string
      payload: {
        started_at: string
        duration_seconds: number
        winner: 'radiant' | 'dire'
        participants: Array<{
          player_id: string
          hero_id: string
          side: 'radiant' | 'dire'
          kills: number
          deaths: number
          assists: number
          net_worth: number
        }>
      }
    }>
    statistics: {
      matches: number
      participations: number
      players: Array<{
        player_id: string
        matches: number
        wins: number
        win_rate: number
        wilson_95: [number, number] | null
        kda_aggregate: number
        metrics: Record<
          string,
          { mean: number | null; observations: number; eligible: number; coverage: number }
        >
      }>
      heroes: Array<{
        hero_id: string
        picks: number
        wins: number
        bans: number
        pick_rate: number | null
        win_rate: number | null
        ban_rate: number | null
        contest_rate: number | null
        pick_eligible: number
        ban_eligible: number
        contest_eligible: number
      }>
      match_metrics: Array<{
        match_id: string
        participants: Array<{
          player_id: string
          hero_id: string
          won: boolean
          kills: number
          deaths: number
          assists: number
          net_worth: number
        }>
        teams: Record<string, { kills: number; net_worth: number }>
      }>
      elo?: {
        current: Array<{ player_id: string; rating: number }>
      }
      combinations?: Array<{
        player_ids: string[]
        size: number
        matches: number
        wins: number
        win_rate: number
        wilson_95: [number, number] | null
      }>
      synergy?: Array<{
        player_ids: [string, string]
        matches: number
        win_rate: number
        baseline_win_rate: number | null
        gain: number | null
        first_without: { wins: number; matches: number; win_rate: number | null }
        second_without: { wins: number; matches: number; win_rate: number | null }
        wilson_95: [number, number] | null
      }>
      rivalries?: Array<{
        first_player_id: string
        second_player_id: string
        matches: number
        wins: number
        win_rate: number
      }>
      gamification?: {
        records: Array<{
          player_id: string
          matches: number
          wins: number
          best_streak: number
          max_kills: number
        }>
      }
    }
  } | null
}

type PublishedPage =
  | 'overview'
  | 'players'
  | 'matches'
  | 'heroes'
  | 'rankings'
  | 'combinations'
  | 'synergy'
  | 'simulator'

export function PublishedDashboard({
  client,
  userId,
  page,
  search,
  selectedPlayer,
  onSelectPlayer,
}: {
  client: SupabaseClient
  userId: string
  page: PublishedPage
  search: string
  selectedPlayer: string | null
  onSelectPlayer: (id: string | null) => void
}) {
  const published = useQuery({
    queryKey: ['private', 'published-dashboard', userId],
    queryFn: () => accountRequest<PublishedSnapshot>(client, '/publications/current'),
    retry: false,
  })

  if (published.isPending) {
    return (
      <div className="loading-state" role="status" aria-label="Carregando publicação">
        <div className="skeleton skeleton-hero" />
        <div className="metric-grid">
          {[0, 1, 2, 3].map((i) => (
            <div className="skeleton skeleton-card" key={i} />
          ))}
        </div>
        <div className="skeleton skeleton-table" />
      </div>
    )
  }
  if (published.isError) {
    return (
      <div className="state-card" role="alert">
        <Database size={32} />
        <h2>Não foi possível carregar a publicação</h2>
        <p>{published.error.message}</p>
        <Button onClick={() => published.refetch()} variant="outline">
          Tentar novamente
        </Button>
      </div>
    )
  }
  if (!published.data?.snapshot) {
    return (
      <div className="state-card" role="status">
        <ShieldCheck size={32} />
        <h2>Publicação oficial pendente</h2>
        <p>
          O administrador ainda não publicou um snapshot. Dados de demonstração não serão usados
          como substituto.
        </p>
      </div>
    )
  }
  const data = published.data
  if (page === 'players') {
    return (
      <PublishedPlayers
        data={data}
        search={search}
        selectedPlayer={selectedPlayer}
        onSelectPlayer={onSelectPlayer}
      />
    )
  }
  if (page === 'matches') return <PublishedMatches data={data} />
  if (page === 'heroes') return <PublishedHeroes data={data} search={search} />
  if (page === 'rankings') return <PublishedRankings data={data} />
  if (page === 'combinations') return <PublishedCombinations data={data} />
  if (page === 'synergy') return <PublishedSynergy data={data} />
  if (page === 'simulator') return <PublishedSimulator data={data} client={client} />
  return <PublishedOverview data={data} client={client} onSelectPlayer={onSelectPlayer} />
}

function playerName(data: PublishedSnapshot, id: string) {
  return data.snapshot?.catalogs.players.find((player) => player.id === id)?.display_name ?? id
}

function heroName(data: PublishedSnapshot, id: string) {
  return data.snapshot?.catalogs.heroes.find((hero) => hero.id === id)?.name ?? id
}

function PublicationNote({ data }: { data: PublishedSnapshot }) {
  const snapshot = data.snapshot!
  return (
    <p className="coverage-note">
      Publicação {data.publication_id?.slice(0, 8)} · motor {snapshot.formula_version} · dados
      oficiais publicados, não cadastro atual
    </p>
  )
}

function PublishedOverview({
  data,
  client,
  onSelectPlayer,
}: {
  data: PublishedSnapshot
  client: SupabaseClient
  onSelectPlayer: (id: string | null) => void
}) {
  const [exportError, setExportError] = useState<string | null>(null)
  const snapshot = data.snapshot!
  const leaders = [...snapshot.statistics.players]
    .sort((a, b) => b.wins - a.wins || b.win_rate - a.win_rate)
    .slice(0, 5)
  const favorites = [...snapshot.statistics.heroes]
    .sort((a, b) => b.picks - a.picks || a.hero_id.localeCompare(b.hero_id))
    .slice(0, 5)
  const matches = snapshot.statistics.matches
  const players = snapshot.statistics.players.length
  const metrics = [
    { icon: Swords, label: 'Partidas publicadas', value: matches, color: 'red' },
    { icon: Users, label: 'Jogadores com partidas', value: players, color: 'purple' },
    {
      icon: Activity,
      label: 'Participações',
      value: snapshot.statistics.participations,
      color: 'blue',
    },
    {
      icon: Trophy,
      label: 'Heróis com registro',
      value: snapshot.statistics.heroes.length,
      color: 'gold',
    },
  ]
  async function exportSnapshot(path: string, filename: string) {
    setExportError(null)
    try {
      await accountDownload(client, path, filename)
    } catch (failure) {
      setExportError(
        failure instanceof Error ? failure.message : 'Não foi possível exportar a publicação.',
      )
    }
  }
  return (
    <>
      <div className="metric-grid">
        {metrics.map(({ icon: Icon, label, value, color }) => (
          <section className="metric-card" key={label}>
            <div className="metric-label">
              {label}
              <span className={`metric-icon ${color}`}>
                <Icon size={18} />
              </span>
            </div>
            <strong>{value}</strong>
            <p>Base exclusiva da publicação</p>
          </section>
        ))}
      </div>
      <div className="overview-grid">
        <section className="panel">
          <div className="panel-heading">
            <div>
              <h2>Destaques do lobby</h2>
              <p>Mais vitórias no snapshot publicado</p>
            </div>
            <div className="published-export-actions">
              <Button
                variant="outline"
                onClick={() =>
                  void exportSnapshot(
                    '/publications/current/export.csv',
                    `nqs-publicacao-${data.publication_id?.slice(0, 8) ?? 'atual'}.csv`,
                  )
                }
              >
                Exportar CSV
              </Button>
              <Button
                variant="ghost"
                onClick={() =>
                  void exportSnapshot(
                    '/publications/current/export.json',
                    `nqs-publicacao-${data.publication_id?.slice(0, 8) ?? 'atual'}.json`,
                  )
                }
              >
                Exportar JSON
              </Button>
            </div>
          </div>
          {exportError && (
            <p className="catalog-note" role="alert">
              {exportError}
            </p>
          )}
          <div className="leader-list">
            {leaders.map((summary, index) => (
              <button
                className="leader-row"
                key={summary.player_id}
                onClick={() => onSelectPlayer(summary.player_id)}
              >
                <span className={`leader-position ${index === 0 ? 'gold' : ''}`}>
                  {String(index + 1).padStart(2, '0')}
                </span>
                <span className="leader-name">
                  {playerName(data, summary.player_id)}
                  <small>{summary.matches} partidas</small>
                </span>
                <span className="leader-value positive">
                  {summary.wins}
                  <small>vitórias</small>
                </span>
                <span className="leader-wr">
                  {summary.win_rate.toFixed(1)}%<small>win rate</small>
                </span>
              </button>
            ))}
          </div>
        </section>
        <section className="panel">
          <div className="panel-heading">
            <div>
              <h2>Mais escolhidos</h2>
              <p>Picks no universo publicado</p>
            </div>
          </div>
          <div className="published-bar-list">
            {favorites.map((hero) => (
              <div className="published-bar-row" key={hero.hero_id}>
                <span>{heroName(data, hero.hero_id)}</span>
                <div aria-label={`${hero.picks} picks`}>
                  <i
                    style={{
                      width: `${favorites[0]?.picks ? (hero.picks / favorites[0].picks) * 100 : 0}%`,
                    }}
                  />
                </div>
                <strong>{hero.picks}</strong>
              </div>
            ))}
          </div>
        </section>
      </div>
      {snapshot.statistics.elo && (
        <div className="overview-grid">
          <section className="panel">
            <div className="panel-heading">
              <div>
                <h2>Ratings Elo publicados</h2>
                <p>1500 inicial · K=32 · escala=400</p>
              </div>
            </div>
            <div className="leader-list">
              {[...snapshot.statistics.elo.current]
                .sort((a, b) => b.rating - a.rating)
                .slice(0, 5)
                .map((rating, index) => (
                  <div className="leader-row" key={rating.player_id}>
                    <span className={`leader-position ${index === 0 ? 'gold' : ''}`}>
                      {String(index + 1).padStart(2, '0')}
                    </span>
                    <span className="leader-name">
                      {playerName(data, rating.player_id)}
                      <small>Rating atual</small>
                    </span>
                    <span className="leader-value gold">{rating.rating.toFixed(0)}</span>
                  </div>
                ))}
            </div>
          </section>
          {snapshot.statistics.gamification && (
            <section className="panel">
              <div className="panel-heading">
                <div>
                  <h2>Recordes do snapshot</h2>
                  <p>Sequências e maiores matanças registradas</p>
                </div>
              </div>
              <div className="leader-list">
                {[...snapshot.statistics.gamification.records]
                  .sort((a, b) => b.best_streak - a.best_streak || b.max_kills - a.max_kills)
                  .slice(0, 5)
                  .map((record) => (
                    <div className="leader-row" key={record.player_id}>
                      <span className="leader-name">
                        {playerName(data, record.player_id)}
                        <small>
                          {record.matches} partidas · {record.wins} vitórias
                        </small>
                      </span>
                      <span className="leader-value gold">
                        {record.best_streak}
                        <small>melhor streak</small>
                      </span>
                      <span className="leader-wr">
                        {record.max_kills}
                        <small>kills máximas</small>
                      </span>
                    </div>
                  ))}
              </div>
            </section>
          )}
        </div>
      )}
      <PublicationNote data={data} />
    </>
  )
}

function PublishedPlayers({
  data,
  search,
  selectedPlayer,
  onSelectPlayer,
}: {
  data: PublishedSnapshot
  search: string
  selectedPlayer: string | null
  onSelectPlayer: (id: string | null) => void
}) {
  const [minimum, setMinimum] = useState(0)
  const snapshot = data.snapshot!
  const normalizedSearch = search.trim().toLocaleLowerCase('pt-BR')
  const players = snapshot.statistics.players.filter((summary) => {
    const name = playerName(data, summary.player_id).toLocaleLowerCase('pt-BR')
    return summary.matches >= minimum && (!normalizedSearch || name.includes(normalizedSearch))
  })
  const selected = players.find((summary) => summary.player_id === selectedPlayer)
  return (
    <>
      {selected && (
        <section className="panel profile-panel">
          <Button variant="ghost" onClick={() => onSelectPlayer(null)}>
            Fechar perfil
          </Button>
          <div className="profile-heading">
            <div>
              <span className="eyebrow">PERFIL PUBLICADO</span>
              <h2>{playerName(data, selected.player_id)}</h2>
            </div>
          </div>
          <div className="profile-metrics">
            <span>
              <small>Partidas</small>
              <strong>{selected.matches}</strong>
            </span>
            <span>
              <small>Vitórias</small>
              <strong className="positive">{selected.wins}</strong>
            </span>
            <span>
              <small>Win rate</small>
              <strong>{selected.win_rate.toFixed(1)}%</strong>
            </span>
            <span>
              <small>KDA agregado</small>
              <strong>{selected.kda_aggregate.toFixed(2)}</strong>
            </span>
            <span>
              <small>NW por minuto</small>
              <strong>{selected.metrics.net_worth_per_minute?.mean?.toFixed(0) ?? '—'}</strong>
            </span>
          </div>
          <h3>Últimas partidas</h3>
          <div className="recent-matches">
            {snapshot.matches
              .filter((match) =>
                match.payload.participants.some(
                  (participant) => participant.player_id === selected.player_id,
                ),
              )
              .slice(-5)
              .reverse()
              .map((match) => {
                const participant = match.payload.participants.find(
                  (row) => row.player_id === selected.player_id,
                )!
                return (
                  <div className="match-row published-match-row" key={match.id}>
                    <span className="match-name">
                      {match.id}
                      <small>{date(match.payload.started_at, true)}</small>
                    </span>
                    <span>{heroName(data, participant.hero_id)}</span>
                    <span
                      className={`winner-badge ${participant.side === match.payload.winner ? 'winner-radiant' : 'winner-dire'}`}
                    >
                      {participant.side === match.payload.winner ? 'Vitória' : 'Derrota'}
                    </span>
                  </div>
                )
              })}
          </div>
        </section>
      )}
      <div className="filter-bar">
        <span>
          <Users size={17} /> {players.length} jogadores encontrados
        </span>
        <div>
          <label>
            Mínimo de partidas
            <select
              aria-label="Mínimo de partidas publicadas"
              value={minimum}
              onChange={(event) => setMinimum(Number(event.target.value))}
            >
              <option value={0}>Sem mínimo</option>
              <option value={5}>5 partidas</option>
              <option value={10}>10 partidas</option>
              <option value={20}>20 partidas</option>
            </select>
          </label>
        </div>
      </div>
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Jogadores do snapshot</h2>
            <p>Perfis baseados exclusivamente nesta publicação</p>
          </div>
        </div>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Jogador</th>
                <th>Partidas</th>
                <th>Vitórias</th>
                <th>WR</th>
                <th>KDA agregado</th>
                <th>Cobertura KDA</th>
              </tr>
            </thead>
            <tbody>
              {players.map((player) => (
                <tr
                  key={player.player_id}
                  className={selectedPlayer === player.player_id ? 'published-selected-row' : ''}
                  onClick={() => onSelectPlayer(player.player_id)}
                >
                  <td>
                    <button
                      className="published-name-button"
                      onClick={() => onSelectPlayer(player.player_id)}
                    >
                      {playerName(data, player.player_id)}
                    </button>
                  </td>
                  <td>{player.matches}</td>
                  <td>{player.wins}</td>
                  <td>{player.win_rate.toFixed(1)}%</td>
                  <td>{player.kda_aggregate.toFixed(2)}</td>
                  <td>
                    {player.metrics.kda?.coverage == null
                      ? '—'
                      : `${(player.metrics.kda.coverage * 100).toFixed(0)}%`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <PublicationNote data={data} />
    </>
  )
}

function PublishedMatches({ data }: { data: PublishedSnapshot }) {
  const [winner, setWinner] = useState('all')
  const [page, setPage] = useState(0)
  const [selectedMatch, setSelectedMatch] = useState<string | null>(null)
  const snapshot = data.snapshot!
  const matches = snapshot.matches.filter(
    (match) => winner === 'all' || match.payload.winner === winner,
  )
  const pages = Math.max(1, Math.ceil(matches.length / 10))
  const current = Math.min(page, pages - 1)
  const visible = matches.slice(current * 10, current * 10 + 10)
  return (
    <>
      <div className="filter-bar">
        <span>
          <Swords size={17} /> {matches.length} partidas encontradas
        </span>
        <div>
          <label>
            Vencedor
            <select
              aria-label="Filtrar vencedor publicado"
              value={winner}
              onChange={(event) => {
                setWinner(event.target.value)
                setPage(0)
              }}
            >
              <option value="all">Todos os resultados</option>
              <option value="radiant">Vitória Radiant</option>
              <option value="dire">Vitória Dire</option>
            </select>
          </label>
        </div>
      </div>
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Partidas publicadas</h2>
            <p>Histórico completo do snapshot atual</p>
          </div>
        </div>
        <div className="recent-matches">
          {visible.map((match) => (
            <button
              className="match-row published-match-row"
              key={match.id}
              onClick={() =>
                setSelectedMatch((current) => (current === match.id ? null : match.id))
              }
            >
              <span
                className={`match-mark ${match.payload.winner === 'radiant' ? 'positive' : 'red'}`}
              >
                <Swords size={19} />
              </span>
              <span className="match-name">
                {match.id}
                <small>{new Date(match.payload.started_at).toLocaleString('pt-BR')}</small>
              </span>
              <span
                className={`winner-badge ${match.payload.winner === 'radiant' ? 'winner-radiant' : 'winner-dire'}`}
              >
                {match.payload.winner === 'radiant' ? 'Radiant' : 'Dire'} venceu
              </span>
              <span className="match-duration">
                {Math.floor(match.payload.duration_seconds / 60)}:
                {String(match.payload.duration_seconds % 60).padStart(2, '0')}
              </span>
            </button>
          ))}
        </div>
        {selectedMatch &&
          (() => {
            const match = matches.find((item) => item.id === selectedMatch)
            const details = snapshot.statistics.match_metrics.find(
              (item) => item.match_id === selectedMatch,
            )
            return match ? (
              <div className="published-match-detail">
                <h3>Participantes da partida</h3>
                {details && (
                  <div className="published-team-totals">
                    <span>
                      Radiant: {details.teams.radiant?.kills ?? '—'} abates ·{' '}
                      {details.teams.radiant?.net_worth ?? '—'} NW
                    </span>
                    <span>
                      Dire: {details.teams.dire?.kills ?? '—'} abates ·{' '}
                      {details.teams.dire?.net_worth ?? '—'} NW
                    </span>
                  </div>
                )}
                {match.payload.participants.map((participant) => (
                  <div key={`${participant.player_id}-${participant.hero_id}`}>
                    <span>
                      {playerName(data, participant.player_id)} · {participant.side}
                    </span>
                    <strong>
                      {heroName(data, participant.hero_id)} · {participant.kills}/
                      {participant.deaths}/{participant.assists}
                    </strong>
                  </div>
                ))}
              </div>
            ) : null
          })()}
        {matches.length === 0 && <p className="coverage-note">Nenhuma partida atende ao filtro.</p>}
        {pages > 1 && (
          <div className="pagination">
            <Button
              variant="outline"
              disabled={current === 0}
              onClick={() => setPage((value) => Math.max(0, value - 1))}
            >
              Anterior
            </Button>
            <span>
              Página {current + 1} de {pages}
            </span>
            <Button
              variant="outline"
              disabled={current === pages - 1}
              onClick={() => setPage((value) => Math.min(pages - 1, value + 1))}
            >
              Próxima
            </Button>
          </div>
        )}
      </section>
      <PublicationNote data={data} />
    </>
  )
}

function PublishedHeroes({ data, search }: { data: PublishedSnapshot; search: string }) {
  const snapshot = data.snapshot!
  const normalizedSearch = search.trim().toLocaleLowerCase('pt-BR')
  const heroes = snapshot.statistics.heroes.filter((hero) =>
    heroName(data, hero.hero_id).toLocaleLowerCase('pt-BR').includes(normalizedSearch),
  )
  return (
    <>
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Heróis publicados</h2>
            <p>{heroes.length} heróis · picks, WR e cobertura são calculados pelo motor oficial</p>
          </div>
        </div>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Herói</th>
                <th>Picks</th>
                <th>Vitórias</th>
                <th>Win rate</th>
                <th>Pick rate</th>
                <th>Cobertura picks</th>
                <th>Ban rate</th>
                <th>Cobertura bans</th>
                <th>Contest rate</th>
                <th>Cobertura contest</th>
              </tr>
            </thead>
            <tbody>
              {heroes.map((hero) => (
                <tr key={hero.hero_id}>
                  <td>{heroName(data, hero.hero_id)}</td>
                  <td>{hero.picks}</td>
                  <td>{hero.wins}</td>
                  <td>{hero.win_rate === null ? '—' : `${hero.win_rate.toFixed(1)}%`}</td>
                  <td>{hero.pick_rate === null ? '—' : `${hero.pick_rate.toFixed(1)}%`}</td>
                  <td>{hero.pick_eligible}</td>
                  <td>{hero.ban_rate === null ? '—' : `${hero.ban_rate.toFixed(1)}%`}</td>
                  <td>{hero.ban_eligible}</td>
                  <td>{hero.contest_rate === null ? '—' : `${hero.contest_rate.toFixed(1)}%`}</td>
                  <td>{hero.contest_eligible}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      {heroes.length === 0 && <p className="coverage-note">Nenhum herói atende à busca.</p>}
      <PublicationNote data={data} />
    </>
  )
}

function PublishedRankings({ data }: { data: PublishedSnapshot }) {
  const statistics = data.snapshot!.statistics
  const ratings = statistics.elo?.current
  if (!ratings?.length) {
    return (
      <div className="state-card" role="status">
        <h2>Rating ainda não disponível</h2>
        <p>O snapshot publicado não contém histórico elegível para calcular Elo.</p>
      </div>
    )
  }
  const summaries = new Map(statistics.players.map((player) => [player.player_id, player]))
  const ranking = [...ratings].sort((a, b) => b.rating - a.rating)
  return (
    <>
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Ranking Elo</h2>
            <p>1500 inicial · K=32 · escala=400 · calculado por ordem cronológica</p>
          </div>
        </div>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Posição</th>
                <th>Jogador</th>
                <th>Rating</th>
                <th>Partidas</th>
                <th>WR</th>
                <th>IC 95% Wilson</th>
              </tr>
            </thead>
            <tbody>
              {ranking.map((row, index) => {
                const summary = summaries.get(row.player_id)
                return (
                  <tr key={row.player_id}>
                    <td>{index + 1}</td>
                    <td>{playerName(data, row.player_id)}</td>
                    <td>{row.rating.toFixed(1)}</td>
                    <td>{summary?.matches ?? 0}</td>
                    <td>{summary ? `${summary.win_rate.toFixed(1)}%` : '—'}</td>
                    <td>
                      {summary?.wilson_95
                        ? `${(summary.wilson_95[0] * 100).toFixed(1)}–${(summary.wilson_95[1] * 100).toFixed(1)}%`
                        : '—'}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </section>
      <PublicationNote data={data} />
    </>
  )
}

function PublishedCombinations({ data }: { data: PublishedSnapshot }) {
  const [size, setSize] = useState('all')
  const [minimum, setMinimum] = useState(1)
  const combinations = data.snapshot!.statistics.combinations
  if (!combinations?.length) {
    return (
      <div className="state-card" role="status">
        <h2>Combinações ainda não disponíveis</h2>
        <p>O snapshot publicado não contém estatísticas avançadas.</p>
      </div>
    )
  }
  const rows = combinations
    .filter((row) => row.matches >= minimum && (size === 'all' || row.size === Number(size)))
    .sort((a, b) => b.matches - a.matches || b.win_rate - a.win_rate)
  return (
    <>
      <div className="filter-bar">
        <span>{rows.length} composições encontradas</span>
        <div>
          <label>
            Tamanho
            <select
              aria-label="Tamanho da composição"
              value={size}
              onChange={(e) => setSize(e.target.value)}
            >
              <option value="all">Todos</option>
              {[2, 3, 4, 5].map((value) => (
                <option key={value} value={value}>
                  {value} jogadores
                </option>
              ))}
            </select>
          </label>
          <label>
            Amostra mínima
            <select
              aria-label="Amostra mínima da composição"
              value={minimum}
              onChange={(e) => setMinimum(Number(e.target.value))}
            >
              {[1, 3, 5, 10].map((value) => (
                <option key={value} value={value}>
                  {value} partidas
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Composições de aliados</h2>
            <p>WR acompanhado de amostra e intervalo de confiança Wilson</p>
          </div>
        </div>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Jogadores</th>
                <th>Tamanho</th>
                <th>Partidas</th>
                <th>Vitórias</th>
                <th>WR</th>
                <th>IC 95%</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.player_ids.join(':')}>
                  <td>{row.player_ids.map((id) => playerName(data, id)).join(' + ')}</td>
                  <td>{row.size}</td>
                  <td>{row.matches}</td>
                  <td>{row.wins}</td>
                  <td>{row.win_rate.toFixed(1)}%</td>
                  <td>
                    {row.wilson_95
                      ? `${(row.wilson_95[0] * 100).toFixed(1)}–${(row.wilson_95[1] * 100).toFixed(1)}%`
                      : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {rows.length === 0 && (
          <p className="coverage-note">Nenhuma composição atende aos filtros.</p>
        )}
      </section>
      <PublicationNote data={data} />
    </>
  )
}

function PublishedSynergy({ data }: { data: PublishedSnapshot }) {
  const [view, setView] = useState<'allies' | 'rivalries'>('allies')
  const statistics = data.snapshot!.statistics
  const alliances = statistics.synergy
  const rivalries = statistics.rivalries
  const missing = view === 'allies' ? !alliances?.length : !rivalries?.length
  return (
    <>
      <div className="account-tabs" role="group" aria-label="Tipo de comparação">
        <button aria-pressed={view === 'allies'} onClick={() => setView('allies')}>
          Aliados
        </button>
        <button aria-pressed={view === 'rivalries'} onClick={() => setView('rivalries')}>
          Confrontos direcionais
        </button>
      </div>
      {missing ? (
        <div className="state-card" role="status">
          <h2>Comparações ainda não disponíveis</h2>
          <p>O snapshot publicado não contém esta análise.</p>
        </div>
      ) : view === 'allies' ? (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <h2>Sinergia observada</h2>
              <p>Ganho = WR juntos − média do WR individual sem o aliado</p>
            </div>
          </div>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Dupla</th>
                  <th>Amostra juntos</th>
                  <th>WR juntos</th>
                  <th>WR individual sem o aliado</th>
                  <th>Ganho observado</th>
                </tr>
              </thead>
              <tbody>
                {[...alliances!]
                  .sort((a, b) => b.matches - a.matches)
                  .map((row) => (
                    <tr key={row.player_ids.join(':')}>
                      <td>{row.player_ids.map((id) => playerName(data, id)).join(' + ')}</td>
                      <td>{row.matches}</td>
                      <td>{row.win_rate.toFixed(1)}%</td>
                      <td>
                        {playerName(data, row.player_ids[0])}:{' '}
                        {row.first_without.win_rate === null
                          ? '—'
                          : `${row.first_without.win_rate.toFixed(1)}%`}
                        {' · '}
                        {row.first_without.matches}j
                        <br />
                        {playerName(data, row.player_ids[1])}:{' '}
                        {row.second_without.win_rate === null
                          ? '—'
                          : `${row.second_without.win_rate.toFixed(1)}%`}
                        {' · '}
                        {row.second_without.matches}j
                      </td>
                      <td>{row.gain === null ? '—' : `${row.gain.toFixed(1)} p.p.`}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <h2>Confrontos direcionais</h2>
              <p>Primeiro jogador venceu como adversário do segundo</p>
            </div>
          </div>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Jogador</th>
                  <th>Adversário</th>
                  <th>Partidas</th>
                  <th>Vitórias</th>
                  <th>WR</th>
                </tr>
              </thead>
              <tbody>
                {[...rivalries!]
                  .sort((a, b) => b.matches - a.matches || b.win_rate - a.win_rate)
                  .map((row) => (
                    <tr key={`${row.first_player_id}:${row.second_player_id}`}>
                      <td>{playerName(data, row.first_player_id)}</td>
                      <td>{playerName(data, row.second_player_id)}</td>
                      <td>{row.matches}</td>
                      <td>{row.wins}</td>
                      <td>{row.win_rate.toFixed(1)}%</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
      <p className="coverage-note">
        Associação observada não implica causalidade. Confrontos são direcionais e resultados usam
        somente partidas da publicação atual.
      </p>
      <PublicationNote data={data} />
    </>
  )
}

function PublishedSimulator({ data, client }: { data: PublishedSnapshot; client: SupabaseClient }) {
  const [selected, setSelected] = useState<string[]>([])
  const [result, setResult] = useState<{
    radiant: string[]
    dire: string[]
    radiant_rating: number
    dire_rating: number
    difference: number
    unrated_player_ids: string[]
  } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const players = data.snapshot!.catalogs.players
  async function balance() {
    setBusy(true)
    setError(null)
    setResult(null)
    try {
      const response = await accountRequest<{
        eligible: boolean
        reason?: string
        radiant?: string[]
        dire?: string[]
        radiant_rating?: number
        dire_rating?: number
        difference?: number
        unrated_player_ids?: string[]
      }>(client, '/simulator/balance', {
        method: 'POST',
        body: JSON.stringify({ player_ids: selected }),
      })
      if (
        !response.eligible ||
        !response.radiant ||
        !response.dire ||
        response.radiant_rating == null ||
        response.dire_rating == null ||
        response.difference == null
      ) {
        throw new Error(response.reason ?? 'Resposta de balanceamento incompleta.')
      }
      setResult({
        radiant: response.radiant,
        dire: response.dire,
        radiant_rating: response.radiant_rating,
        dire_rating: response.dire_rating,
        difference: response.difference,
        unrated_player_ids: response.unrated_player_ids ?? [],
      })
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Falha ao balancear os times.')
    } finally {
      setBusy(false)
    }
  }
  function togglePlayer(playerId: string, checked: boolean) {
    setSelected((current) =>
      checked
        ? current.length < 10
          ? [...current, playerId]
          : current
        : current.filter((id) => id !== playerId),
    )
    setResult(null)
  }
  return (
    <>
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Balancear dez jogadores</h2>
            <p>Busca a menor diferença média entre as 126 divisões distintas 5×5.</p>
          </div>
        </div>
        <div className="published-player-picker">
          {players.map((player) => (
            <label key={player.id}>
              <input
                type="checkbox"
                checked={selected.includes(player.id)}
                disabled={!selected.includes(player.id) && selected.length === 10}
                onChange={(event) => togglePlayer(player.id, event.target.checked)}
              />
              {player.display_name}
            </label>
          ))}
        </div>
        <p className="coverage-note">
          Sem histórico Elo, o rating inicial definido é 1500. O cálculo considera somente esta
          publicação.
        </p>
        <p className="coverage-note">{selected.length} de 10 selecionados</p>
        <div className="catalog-editor">
          <Button disabled={busy || selected.length !== 10} onClick={() => void balance()}>
            {busy ? 'Calculando...' : 'Sugerir times'}
          </Button>
          {error && <p role="alert">{error}</p>}
        </div>
      </section>
      {result && (
        <section className="overview-grid">
          {[
            { title: 'Radiant', ids: result.radiant, rating: result.radiant_rating },
            { title: 'Dire', ids: result.dire, rating: result.dire_rating },
          ].map((team) => (
            <section className="panel" key={team.title}>
              <div className="panel-heading">
                <div>
                  <h2>{team.title}</h2>
                  <p>Rating médio {team.rating.toFixed(1)}</p>
                </div>
              </div>
              <div className="published-bar-list">
                {team.ids.map((id) => (
                  <div className="published-bar-row" key={id}>
                    <span>{playerName(data, id)}</span>
                  </div>
                ))}
              </div>
            </section>
          ))}
          <p className="coverage-note">
            Diferença entre times: {result.difference.toFixed(1)} rating. O resultado é uma sugestão
            estatística, não previsão de vitória.
          </p>
          {result.unrated_player_ids.length > 0 && (
            <p className="coverage-note">
              {result.unrated_player_ids.length} jogadores sem histórico receberam rating inicial
              1500.
            </p>
          )}
        </section>
      )}
      <PublicationNote data={data} />
    </>
  )
}
