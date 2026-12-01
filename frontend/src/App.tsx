import { useEffect, useRef, useState, type ReactNode } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  Activity,
  Boxes,
  Check,
  CircleHelp,
  Clock3,
  Crosshair,
  Database,
  FlaskConical,
  Gamepad2,
  LayoutDashboard,
  LockKeyhole,
  Menu,
  PanelLeftClose,
  Search,
  ShieldCheck,
  Swords,
  Trophy,
  Users,
  X,
} from 'lucide-react'
import { Button } from './components/ui/button'
import { Avatar, Emblem } from './components/Emblem'
import { MatchDialog } from './components/MatchDialog'
import { PlayerTable, Form } from './components/PlayerTable'
import { date, duration, fetchDataset, labels, normalize, number, percent } from './lib'
import type { Dataset, Match, Page } from './types'
import { AccountPage } from './auth/AccountPage'
import { PublishedDashboard } from './auth/PublishedDashboard'
import { useAuth } from './auth/context'
import { accountRequest } from './auth/api'
import type { AccountProfile } from './auth/types'

const navigation = [
  { id: 'overview', icon: LayoutDashboard },
  { id: 'players', icon: Users },
  { id: 'matches', icon: Swords },
  { id: 'heroes', icon: Crosshair },
] as const
const intelligenceNavigation = [
  { id: 'rankings', icon: Trophy },
  { id: 'combinations', icon: Boxes },
  { id: 'synergy', icon: Activity },
  { id: 'simulator', icon: Users },
] as const

function currentPage(): Page {
  const hash = window.location.hash.slice(1)
  return Object.hasOwn(labels, hash) ? (hash as Page) : 'overview'
}

export function App() {
  const [page, setPage] = useState<Page>(currentPage)
  const [sidebar, setSidebar] = useState(false)
  const [collapsed, setCollapsed] = useState(false)
  const [search, setSearch] = useState('')
  const [match, setMatch] = useState<Match | null>(null)
  const [player, setPlayer] = useState<string | null>(null)
  const auth = useAuth()
  const searchInput = useRef<HTMLInputElement>(null)
  const version = useQuery({
    queryKey: ['version'],
    queryFn: async () => {
      const response = await fetch('/api/v1/version', { cache: 'no-store' })
      if (!response.ok) throw new Error('API indisponível.')
      return response.json() as Promise<{ demo_available: boolean }>
    },
  })
  const profile = useQuery({
    queryKey: ['private', 'profile', auth.session?.user.id],
    queryFn: () => accountRequest<AccountProfile>(auth.client!, '/auth/me'),
    enabled: !!auth.session && !!auth.client && version.data?.demo_available === false,
    retry: false,
  })
  const realDashboard =
    version.data?.demo_available === false &&
    auth.session !== null &&
    profile.isSuccess &&
    profile.data.status === 'APPROVED'
  const accountPage =
    page === 'account' || (version.data?.demo_available === false && !realDashboard)
  const query = useQuery({
    queryKey: ['demo-dataset'],
    queryFn: ({ signal }) => fetchDataset(signal),
    enabled: version.data?.demo_available === true && !accountPage,
  })

  useEffect(() => {
    const handler = () => {
      setPage(currentPage())
      setSidebar(false)
    }
    window.addEventListener('hashchange', handler)
    return () => window.removeEventListener('hashchange', handler)
  }, [])

  useEffect(() => {
    const shortcut = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null
      if (
        event.key === '/' &&
        !event.ctrlKey &&
        !event.metaKey &&
        !target?.closest('input, textarea, [contenteditable="true"]')
      ) {
        event.preventDefault()
        searchInput.current?.focus()
      }
    }
    window.addEventListener('keydown', shortcut)
    return () => window.removeEventListener('keydown', shortcut)
  }, [])

  function navigate(next: Page) {
    window.location.hash = next
    setPage(next)
    setPlayer(null)
    setSidebar(false)
    setSearch('')
  }

  return (
    <div className={`app-shell ${collapsed ? 'sidebar-collapsed' : ''}`}>
      <a
        href="#main"
        className="skip-link"
        onClick={(event) => {
          event.preventDefault()
          document.getElementById('main')?.focus()
        }}
      >
        Pular para o conteúdo
      </a>
      {sidebar && (
        <button
          className="mobile-backdrop"
          aria-label="Fechar menu"
          onClick={() => setSidebar(false)}
        />
      )}
      <aside className={`sidebar ${sidebar ? 'sidebar-open' : ''}`}>
        <a
          href="#overview"
          className="brand"
          aria-label="NQS+ Dota Stats, início"
          onClick={() => navigate('overview')}
        >
          <span className="brand-word">
            NQS<span>+</span>
          </span>
          <span className="brand-caption">DOTA STATS</span>
        </a>
        <button
          className="icon-button sidebar-toggle"
          onClick={() => setCollapsed(!collapsed)}
          aria-label={collapsed ? 'Expandir menu' : 'Recolher menu'}
        >
          <PanelLeftClose size={17} />
        </button>
        <div className="group-label">PLATAFORMA</div>
        <nav aria-label="Navegação principal">
          {navigation.map(({ id, icon: Icon }) => (
            <button
              key={id}
              title={labels[id]}
              className={`nav-link ${page === id ? 'nav-active' : ''}`}
              onClick={() => navigate(id)}
              aria-current={page === id ? 'page' : undefined}
              disabled={version.data?.demo_available === false && !realDashboard}
            >
              <Icon size={19} />
              <span>{labels[id]}</span>
              {id === 'matches' && query.data && <small>{query.data.overview.matches}</small>}
            </button>
          ))}
        </nav>
        <div className="group-label intelligence-label">INTELIGÊNCIA</div>
        {realDashboard ? (
          <nav aria-label="Inteligência competitiva">
            {intelligenceNavigation.map(({ id, icon: Icon }) => (
              <button
                key={id}
                title={labels[id]}
                className={`nav-link ${page === id ? 'nav-active' : ''}`}
                onClick={() => navigate(id)}
                aria-current={page === id ? 'page' : undefined}
              >
                <Icon size={19} />
                <span>{labels[id]}</span>
              </button>
            ))}
          </nav>
        ) : (
          <div className="future-nav">
            <span title="Disponível após publicar estatísticas oficiais">
              <Trophy size={18} />
              <span>Rankings</span>
              <LockKeyhole size={13} />
            </span>
            <span title="Disponível após publicar estatísticas oficiais">
              <Boxes size={18} />
              <span>Composições</span>
              <LockKeyhole size={13} />
            </span>
            <span title="Disponível após publicar estatísticas oficiais">
              <Activity size={18} />
              <span>Sinergia</span>
              <LockKeyhole size={13} />
            </span>
          </div>
        )}
        <div className="sidebar-bottom">
          <div className="sidebar-note">
            <FlaskConical size={21} />
            <strong>Conheça o terreno.</strong>
            <p>Explore a plataforma com dados de demonstração.</p>
            <span>FASE 02 · FUNDAÇÃO</span>
          </div>
          <button
            className={`nav-link ${accountPage ? 'nav-active' : ''}`}
            onClick={() => navigate('account')}
            title="Minha conta"
          >
            <ShieldCheck size={18} />
            <span>Minha conta</span>
          </button>
          <button
            className={`nav-link ${page === 'foundation' ? 'nav-active' : ''}`}
            onClick={() => navigate('foundation')}
            title="Sobre a plataforma"
          >
            <CircleHelp size={18} />
            <span>Sobre a plataforma</span>
          </button>
          <div className="sidebar-profile">
            <span className="profile-icon">
              <Gamepad2 size={20} />
            </span>
            <span>
              Visitante<span className="muted">Ambiente local</span>
            </span>
            <span className="profile-badge">{version.data?.demo_available ? 'DEMO' : 'CONTA'}</span>
          </div>
        </div>
      </aside>
      <div className="main-shell">
        <header className="topbar">
          <div className="breadcrumb">
            <button
              className="icon-button mobile-menu"
              onClick={() => setSidebar(true)}
              aria-label="Abrir menu"
            >
              <Menu size={21} />
            </button>
            <span>NQS+</span>
            <span className="breadcrumb-divider">/</span>
            <strong>{accountPage ? labels.account : labels[page]}</strong>
          </div>
          <div className="topbar-right">
            <span className="private-label">
              <ShieldCheck size={15} /> Plataforma privada
            </span>
            <Button variant="outline" onClick={() => navigate('account')}>
              <ShieldCheck size={16} /> Minha conta
            </Button>
          </div>
        </header>
        <div className="demo-notice">
          <FlaskConical size={16} />
          <span>
            {version.data?.demo_available
              ? 'Você está explorando uma demonstração. Todos os jogadores e resultados são fictícios.'
              : realDashboard
                ? 'Você está consultando uma publicação oficial. Os cadastros e estatísticas refletem o snapshot histórico publicado.'
                : 'Área de contas reservada. Acesso aos dados do grupo requer e-mail confirmado e aprovação.'}
          </span>
          <span className="notice-meta">
            {version.data?.demo_available
              ? 'Nenhuma partida real importada'
              : realDashboard
                ? 'Snapshot imutável'
                : 'Permissões verificadas no servidor'}
          </span>
        </div>
        <main id="main" tabIndex={-1}>
          <div className="page-header">
            <div>
              <span className="eyebrow">NQS+ DOTA STATS</span>
              <h1>
                {accountPage
                  ? labels.account
                  : player && page === 'players'
                    ? 'Perfil do jogador'
                    : labels[page]}
              </h1>
              <p>
                {accountPage
                  ? 'Identidade, perfil e acesso ao nosso lobby.'
                  : page === 'overview'
                    ? 'Cada partida conta. Encontre a sua próxima evolução.'
                    : page === 'players'
                      ? 'Quem está no lobby. Quem está fazendo a diferença.'
                      : page === 'matches'
                        ? 'O histórico de cada confronto, em um só lugar.'
                        : page === 'heroes'
                          ? 'Os heróis que dão forma às nossas partidas.'
                          : 'Uma base sólida para o próximo nível.'}
              </p>
            </div>
            {['overview', 'players', 'heroes'].includes(page) && !accountPage && (
              <label className="search-box">
                <Search size={17} />
                <input
                  ref={searchInput}
                  aria-label="Buscar jogador ou alias"
                  placeholder="Buscar jogador ou alias..."
                  value={search}
                  onChange={(event) => {
                    setSearch(event.target.value)
                    if (page !== 'players' && page !== 'heroes') {
                      setPage('players')
                      window.location.hash = 'players'
                    }
                    setPlayer(null)
                  }}
                />
                <kbd>/</kbd>
              </label>
            )}
          </div>
          {accountPage ? (
            <AccountPage />
          ) : realDashboard && auth.client ? (
            <PublishedDashboard
              client={auth.client}
              userId={auth.session!.user.id}
              page={page === 'foundation' ? 'overview' : page}
              search={search}
              selectedPlayer={player}
              onSelectPlayer={setPlayer}
            />
          ) : version.data?.demo_available &&
            !['overview', 'players', 'matches', 'heroes', 'foundation', 'account'].includes(
              page,
            ) ? (
            <div className="state-card" role="status">
              <h2>Estatísticas oficiais indisponíveis na demonstração</h2>
              <p>As análises competitivas aparecem somente para contas aprovadas com publicação.</p>
            </div>
          ) : version.isError ? (
            <div className="state-card" role="alert">
              <h2>Não foi possível conectar</h2>
              <p>{version.error.message}</p>
              <Button onClick={() => version.refetch()}>Tentar novamente</Button>
            </div>
          ) : query.isPending ? (
            <Loading />
          ) : query.isError ? (
            <div className="state-card" role="alert">
              <Database size={32} />
              <h2>Não foi possível conectar</h2>
              <p>{query.error.message}</p>
              <Button onClick={() => query.refetch()}>Tentar novamente</Button>
            </div>
          ) : (
            query.data && (
              <>
                {page === 'overview' && (
                  <Overview
                    data={query.data}
                    navigate={navigate}
                    onMatch={setMatch}
                    onPlayer={(id) => {
                      navigate('players')
                      setPlayer(id)
                    }}
                  />
                )}
                {page === 'players' && (
                  <Players
                    data={query.data}
                    search={search}
                    selected={player}
                    onSelect={setPlayer}
                    onMatch={setMatch}
                  />
                )}
                {page === 'matches' && <Matches data={query.data} onMatch={setMatch} />}
                {page === 'heroes' && <Heroes data={query.data} />}
                {page === 'foundation' && <Foundation data={query.data} />}
                <MatchDialog match={match} data={query.data} close={() => setMatch(null)} />
              </>
            )
          )}
          <footer>
            <span>
              <strong>
                NQS<span className="red">+</span>
              </strong>{' '}
              Every match. Every player. Every stat.
            </span>
            <span>
              v0.1.0 <span className="footer-dot">·</span> America/Cuiaba{' '}
              <span className="footer-dot">·</span>{' '}
              {version.data?.demo_available ? 'Dados sintéticos' : 'Área de contas'}
            </span>
          </footer>
        </main>
      </div>
    </div>
  )
}

function Loading() {
  return (
    <div className="loading-state" role="status" aria-label="Carregando demonstração">
      <div className="skeleton skeleton-hero" />
      <div className="metric-grid">
        {[0, 1, 2, 3].map((i) => (
          <div className="skeleton skeleton-card" key={i} />
        ))}
      </div>
      <div className="skeleton skeleton-table" />
      <span className="sr-only">Carregando demonstração...</span>
    </div>
  )
}

function Panel({
  title,
  note,
  action,
  children,
  className = '',
}: {
  title: string
  note?: string
  action?: ReactNode
  children: ReactNode
  className?: string
}) {
  return (
    <section className={`panel ${className}`}>
      <div className="panel-heading">
        <div>
          <h2>{title}</h2>
          {note && <p>{note}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  )
}

function Overview({
  data,
  navigate,
  onMatch,
  onPlayer,
}: {
  data: Dataset
  navigate: (page: Page) => void
  onMatch: (m: Match) => void
  onPlayer: (id: string) => void
}) {
  const metrics = [
    {
      icon: Swords,
      label: 'Partidas disputadas',
      value: number(data.overview.matches),
      sub: `${data.overview.activity.length} sessões de demonstração`,
      color: 'red',
    },
    {
      icon: Users,
      label: 'Jogadores no grupo',
      value: number(data.overview.players),
      sub: 'Composições sempre diferentes',
      color: 'purple',
    },
    {
      icon: Crosshair,
      label: 'Heróis utilizados',
      value: number(data.overview.heroes),
      sub: 'Um novo draft a cada partida',
      color: 'blue',
    },
    {
      icon: Clock3,
      label: 'Duração média',
      value: duration(data.overview.average_duration_seconds),
      sub: 'Minutos de jogo por partida',
      color: 'gold',
    },
  ]
  const leaders = [...data.player_summaries]
    .sort((a, b) => b.wins - a.wins || a.player_id.localeCompare(b.player_id))
    .slice(0, 5)
  const mostPlayed = [...data.hero_summaries]
    .sort((a, b) => b.picks - a.picks || a.hero_id.localeCompare(b.hero_id))
    .slice(0, 5)
  return (
    <>
      <section className="hero-banner">
        <div className="hero-content">
          <span className="hero-tag">
            <span /> PLAY. ANALYZE. EVOLVE.
          </span>
          <h2>
            O jogo acaba.
            <br />A evolução <em>continua.</em>
          </h2>
          <p>
            Seu grupo. Suas partidas. Uma nova perspectiva
            <br className="desktop-break" /> sobre tudo o que acontece no lobby.
          </p>
          <Button onClick={() => navigate('matches')}>
            <Swords size={17} /> Explorar partidas
          </Button>
        </div>
        <div className="hero-art" aria-hidden="true">
          <div className="arena-orbit orbit-one" />
          <div className="arena-orbit orbit-two" />
          <div className="arena-grid" />
          <div className="arena-cross cross-one" />
          <div className="arena-cross cross-two" />
          <div className="arena-diamond">
            <span>+</span>
          </div>
          <span className="arena-caption">EVERY MATCH. EVERY PLAYER. EVERY STAT.</span>
        </div>
        <span className="hero-demo">AMBIENTE DE DEMONSTRAÇÃO</span>
      </section>
      <div className="metric-grid">
        {metrics.map(({ icon: Icon, label, value, sub, color }) => (
          <section className="metric-card" key={label}>
            <div className="metric-label">
              {label}
              <span className={`metric-icon ${color}`}>
                <Icon size={18} />
              </span>
            </div>
            <strong>{value}</strong>
            <p>{sub}</p>
          </section>
        ))}
      </div>
      <div className="overview-grid">
        <Panel
          title="Destaques do lobby"
          note="Jogadores com mais vitórias · todo o histórico"
          action={
            <Button variant="ghost" onClick={() => navigate('players')}>
              Ver jogadores
            </Button>
          }
        >
          <div className="leader-list">
            {leaders.map((summary, index) => {
              const p = data.players.find((p) => p.id === summary.player_id)!
              return (
                <button className="leader-row" key={p.id} onClick={() => onPlayer(p.id)}>
                  <span className={`leader-position ${index === 0 ? 'gold' : ''}`}>
                    {index === 0 ? <Trophy size={17} /> : String(index + 1).padStart(2, '0')}
                  </span>
                  <Avatar player={p} />
                  <span className="leader-name">
                    {p.nickname}
                    <small>{summary.matches} partidas</small>
                  </span>
                  <Form values={summary.recent_results} />
                  <span className="leader-value positive">
                    {summary.wins}
                    <small>vitórias</small>
                  </span>
                  <span className="leader-wr">
                    {percent(summary.win_rate)}
                    <small>win rate</small>
                  </span>
                </button>
              )
            })}
          </div>
          <div className="panel-bottom">
            <ShieldCheck size={14} /> Resultados fictícios. Ranking oficial em uma próxima fase.
          </div>
        </Panel>
        <Panel title="Ritmo das partidas" note="Duração das últimas 12 partidas sintéticas">
          <div className="duration-chart">
            <div className="chart-labels">
              <span>60 min</span>
              <span>40 min</span>
              <span>20 min</span>
            </div>
            <div
              className="chart-bars"
              role="img"
              aria-label="Gráfico de duração das últimas doze partidas"
            >
              {data.matches
                .slice(0, 12)
                .reverse()
                .map((m) => (
                  <button
                    key={m.id}
                    style={{ height: `${(m.duration_seconds / 3600) * 100}%` }}
                    onClick={() => onMatch(m)}
                    title={`${m.id}: ${duration(m.duration_seconds)}`}
                    aria-label={`Ver ${m.id}, duração ${duration(m.duration_seconds)}`}
                  />
                ))}
            </div>
          </div>
          <div className="chart-axis">
            <span>Mais antigas</span>
            <span>Mais recentes</span>
          </div>
          <div className="chart-legend">
            <span /> Duração em minutos <span className="chart-synthetic">SÉRIE SINTÉTICA</span>
          </div>
        </Panel>
      </div>
      <div className="overview-grid">
        <Panel
          title="Últimos confrontos"
          note="Um olhar sobre as partidas mais recentes"
          action={
            <Button variant="ghost" onClick={() => navigate('matches')}>
              Ver todas
            </Button>
          }
        >
          <div className="recent-matches">
            {data.matches.slice(0, 4).map((m) => (
              <MatchRow key={m.id} match={m} data={data} onSelect={onMatch} />
            ))}
          </div>
        </Panel>
        <Panel
          title="Os favoritos do draft"
          note="Heróis com mais escolhas na demonstração"
          action={
            <Button variant="ghost" onClick={() => navigate('heroes')}>
              Ver heróis
            </Button>
          }
        >
          <div className="hero-list">
            {mostPlayed.map((s) => {
              const hero = data.heroes.find((h) => h.id === s.hero_id)!
              return (
                <div className="hero-list-row" key={hero.id}>
                  <Emblem hero={hero} />
                  <span className="hero-list-name">
                    {hero.name}
                    <small>{s.picks} escolhas</small>
                  </span>
                  <div className="hero-pick-bar">
                    <i
                      style={{
                        width: `${(s.picks / mostPlayed[0].picks) * 100}%`,
                        backgroundColor: hero.color,
                      }}
                    />
                  </div>
                  <strong>
                    {percent(s.win_rate)}
                    <small>win rate</small>
                  </strong>
                </div>
              )
            })}
          </div>
        </Panel>
      </div>
    </>
  )
}

function MatchRow({
  match,
  data,
  onSelect,
}: {
  match: Match
  data: Dataset
  onSelect: (m: Match) => void
}) {
  return (
    <button className="match-row" onClick={() => onSelect(match)}>
      <span className={`match-mark ${match.winner === 'radiant' ? 'positive' : 'red'}`}>
        <Swords size={19} />
      </span>
      <span className="match-name">
        {match.id.replace('demo-m', 'NQS #')}
        <small>{date(match.started_at)}</small>
      </span>
      <span className="match-heroes">
        {match.participants.slice(0, 5).map((p) => (
          <Emblem key={p.player_id} hero={data.heroes.find((h) => h.id === p.hero_id)!} />
        ))}
      </span>
      <span
        className={`winner-badge ${match.winner === 'radiant' ? 'winner-radiant' : 'winner-dire'}`}
      >
        {match.winner === 'radiant' ? 'Radiant' : 'Dire'} venceu
      </span>
      <span className="match-duration">{duration(match.duration_seconds)}</span>
    </button>
  )
}

function Players({
  data,
  search,
  selected,
  onSelect,
  onMatch,
}: {
  data: Dataset
  search: string
  selected: string | null
  onSelect: (id: string | null) => void
  onMatch: (m: Match) => void
}) {
  const [minimum, setMinimum] = useState(0)
  const [selectedHero, setSelectedHero] = useState('all')
  const players = data.players.filter((p) => {
    const summary = data.player_summaries.find((s) => s.player_id === p.id)!
    return (
      normalize(`${p.nickname} ${p.alias ?? ''}`).includes(normalize(search)) &&
      summary.matches >= minimum &&
      (selectedHero === 'all' || summary.favorite_hero_id === selectedHero)
    )
  })
  const player = data.players.find((p) => p.id === selected)
  const summary = data.player_summaries.find((s) => s.player_id === selected)
  return (
    <>
      {player && summary && (
        <section className="panel profile-panel">
          <Button variant="ghost" onClick={() => onSelect(null)}>
            Fechar perfil <X size={15} />
          </Button>
          <div className="profile-heading">
            <Avatar player={player} />
            <div>
              <span className="eyebrow">JOGADOR FICTÍCIO</span>
              <h2>{player.nickname}</h2>
              {player.alias && <p className="muted">Alias: {player.alias}</p>}
            </div>
          </div>
          <div className="profile-metrics">
            <span>
              <small>Partidas</small>
              <strong>{summary.matches}</strong>
            </span>
            <span>
              <small>Vitórias</small>
              <strong className="positive">{summary.wins}</strong>
            </span>
            <span>
              <small>Win rate</small>
              <strong>{percent(summary.win_rate)}</strong>
            </span>
            <span>
              <small>KDA agregado</small>
              <strong>{number(summary.kda, 2)}</strong>
            </span>
            <span>
              <small>Patrimônio médio</small>
              <strong className="gold">{number(summary.net_worth_average)}</strong>
            </span>
          </div>
          <h3>Últimas partidas</h3>
          {data.matches
            .filter((m) => m.participants.some((p) => p.player_id === player.id))
            .slice(0, 3)
            .map((m) => (
              <MatchRow key={m.id} match={m} data={data} onSelect={onMatch} />
            ))}
        </section>
      )}
      <div className="filter-bar">
        <span>
          <Users size={17} /> {players.length} jogadores encontrados
        </span>
        <div>
          <label>
            Herói favorito
            <select
              aria-label="Filtrar por herói favorito"
              value={selectedHero}
              onChange={(e) => setSelectedHero(e.target.value)}
            >
              <option value="all">Todos os heróis</option>
              {data.heroes.map((h) => (
                <option key={h.id} value={h.id}>
                  {h.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Mínimo de partidas
            <select
              aria-label="Mínimo de partidas"
              value={minimum}
              onChange={(e) => setMinimum(Number(e.target.value))}
            >
              <option value={0}>Sem mínimo</option>
              <option value={60}>60 partidas</option>
              <option value={75}>75 partidas</option>
            </select>
          </label>
        </div>
      </div>
      <Panel
        title="O lobby NQS+"
        note="Clique em um jogador para conhecer o perfil. Ordene pelas colunas."
      >
        <PlayerTable data={data} players={players} onSelect={onSelect} />
      </Panel>
      <p className="coverage-note">
        KDA agregado = (kills + assists acumulados) / máximo(deaths acumuladas, 1). Métricas básicas
        de prévia; motor oficial ainda não implementado.
      </p>
    </>
  )
}

function Matches({ data, onMatch }: { data: Dataset; onMatch: (m: Match) => void }) {
  const [winner, setWinner] = useState('all')
  const [player, setPlayer] = useState('all')
  const [page, setPage] = useState(0)
  const matches = data.matches.filter(
    (m) =>
      (winner === 'all' || m.winner === winner) &&
      (player === 'all' || m.participants.some((p) => p.player_id === player)),
  )
  const pages = Math.max(1, Math.ceil(matches.length / 10))
  const current = Math.min(page, pages - 1)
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
              aria-label="Filtrar vencedor"
              value={winner}
              onChange={(e) => {
                setWinner(e.target.value)
                setPage(0)
              }}
            >
              <option value="all">Todos os resultados</option>
              <option value="radiant">Vitória Radiant</option>
              <option value="dire">Vitória Dire</option>
            </select>
          </label>
          <label>
            Jogador
            <select
              aria-label="Filtrar jogador"
              value={player}
              onChange={(e) => {
                setPlayer(e.target.value)
                setPage(0)
              }}
            >
              <option value="all">Todos os jogadores</option>
              {data.players.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.nickname}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>
      <Panel
        title="Histórico de partidas"
        note="Horários apresentados em America/Cuiaba · dados fictícios"
      >
        {matches.slice(current * 10, current * 10 + 10).map((m) => (
          <MatchRow key={m.id} match={m} data={data} onSelect={onMatch} />
        ))}
        {matches.length === 0 && (
          <p className="empty-inline">Nenhuma partida corresponde aos filtros.</p>
        )}
        <div className="pagination">
          <span>
            Página {current + 1} de {pages}
          </span>
          <div>
            <Button variant="outline" disabled={current === 0} onClick={() => setPage(current - 1)}>
              Anterior
            </Button>
            <Button
              variant="outline"
              disabled={current + 1 >= pages}
              onClick={() => setPage(current + 1)}
            >
              Próxima
            </Button>
          </div>
        </div>
      </Panel>
    </>
  )
}

function Heroes({ data }: { data: Dataset }) {
  const [attribute, setAttribute] = useState('all')
  const [sort, setSort] = useState('picks')
  const heroes = data.heroes
    .filter((h) => attribute === 'all' || h.attribute === attribute)
    .map((h) => ({ ...h, ...data.hero_summaries.find((s) => s.hero_id === h.id)! }))
    .sort((a, b) =>
      sort === 'name'
        ? a.name.localeCompare(b.name)
        : b.picks - a.picks || a.id.localeCompare(b.id),
    )
  return (
    <>
      <div className="filter-bar">
        <span>
          <Crosshair size={17} /> {heroes.length} heróis · catálogo de demonstração
        </span>
        <div>
          <label>
            Atributo
            <select
              aria-label="Filtrar atributo"
              value={attribute}
              onChange={(e) => setAttribute(e.target.value)}
            >
              <option value="all">Todos os atributos</option>
              {['Força', 'Agilidade', 'Inteligência'].map((a) => (
                <option key={a}>{a}</option>
              ))}
            </select>
          </label>
          <label>
            Ordenar por
            <select
              aria-label="Ordenar heróis"
              value={sort}
              onChange={(e) => setSort(e.target.value)}
            >
              <option value="picks">Mais escolhidos</option>
              <option value="name">Nome</option>
            </select>
          </label>
        </div>
      </div>
      <div className="hero-catalog">
        {heroes.map((h) => (
          <section className="hero-card" key={h.id}>
            <Emblem hero={h} large />
            <span className="hero-attribute">{h.attribute}</span>
            <h2>{h.name}</h2>
            <div>
              <span>
                <small>Escolhas</small>
                <strong>{h.picks}</strong>
              </span>
              <span>
                <small>Win rate</small>
                <strong className="positive">{percent(h.win_rate)}</strong>
              </span>
            </div>
          </section>
        ))}
      </div>
      <p className="coverage-note">
        Catálogo parcial de referência, sem imagens oficiais. Escolhas e resultados são sintéticos;
        não refletem o meta atual do Dota 2.
      </p>
    </>
  )
}

function Foundation({ data }: { data: Dataset }) {
  return (
    <div className="foundation-grid">
      <Panel title="O começo de uma nova partida" note="FASE 02 · Fundação web">
        <p className="foundation-intro">
          Uma plataforma feita para o nosso lobby. A base está sendo construída para transformar
          partidas em conhecimento, com privacidade e transparência.
        </p>
        <ul className="foundation-list">
          {[
            'API FastAPI e contrato de demonstração',
            'React, TypeScript e navegação responsiva',
            'Banco SQLAlchemy e migrations Alembic',
            'Dados fictícios com geração reproduzível',
          ].map((t) => (
            <li key={t}>
              <Check size={18} className="positive" />
              {t}
            </li>
          ))}
        </ul>
        <div className="next-phase">
          <LockKeyhole size={22} />
          <div>
            <h3>Próximo passo: autenticação</h3>
            <p>
              Contas, aprovação e permissões serão implementadas na FASE 03, mediante autorização.
              Esta demonstração não oferece acesso a dados privados.
            </p>
          </div>
        </div>
      </Panel>
      <Panel title="Dados com origem clara" note="Nenhuma integração com o Dota está ativa">
        <dl className="metadata">
          <div>
            <dt>Ambiente</dt>
            <dd>Demonstração local</dd>
          </div>
          <div>
            <dt>Seed reproduzível</dt>
            <dd>{data.seed}</dd>
          </div>
          <div>
            <dt>Versão do gerador</dt>
            <dd>{data.generator_version}</dd>
          </div>
          <div>
            <dt>Participações</dt>
            <dd>{number(data.overview.participations)}</dd>
          </div>
          <div>
            <dt>Validação de replays</dt>
            <dd className="gold">Pendente · FASE 00A</dd>
          </div>
          <div>
            <dt>Importações reais</dt>
            <dd>Não disponíveis</dd>
          </div>
        </dl>
        <p className="digest-label">SHA-256 DO CONJUNTO SINTÉTICO</p>
        <code className="digest">{data.digest}</code>
      </Panel>
    </div>
  )
}
