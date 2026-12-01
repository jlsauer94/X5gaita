export type Side = 'radiant' | 'dire'
export type Page =
  | 'overview'
  | 'players'
  | 'matches'
  | 'heroes'
  | 'rankings'
  | 'combinations'
  | 'synergy'
  | 'simulator'
  | 'foundation'
  | 'account'
export interface Player {
  id: string
  nickname: string
  color: string
  alias: string | null
}
export interface Hero {
  id: string
  name: string
  attribute: string
  color: string
}
export interface Participation {
  player_id: string
  hero_id: string
  side: Side
  slot: number
  kills: number
  deaths: number
  assists: number
  net_worth: number
  net_worth_series: { elapsed_seconds: number; value: number }[]
}
export interface Match {
  id: string
  started_at: string
  duration_seconds: number
  winner: Side
  bans: string[] | null
  draft_complete: boolean
  participants: Participation[]
}
export interface PlayerSummary {
  player_id: string
  matches: number
  wins: number
  losses: number
  win_rate: number | null
  kda: number | null
  net_worth_average: number | null
  favorite_hero_id: string | null
  recent_results: boolean[]
}
export interface HeroSummary {
  hero_id: string
  picks: number
  wins: number
  win_rate: number | null
}
export interface Dataset {
  schema_version: 'demo-0.1.0'
  dataset_id: string
  is_synthetic: true
  seed: number
  generator_version: string
  digest: string
  players: Player[]
  heroes: Hero[]
  matches: Match[]
  player_summaries: PlayerSummary[]
  hero_summaries: HeroSummary[]
  overview: {
    matches: number
    players: number
    participations: number
    heroes: number
    kills: number
    average_duration_seconds: number | null
    radiant_wins: number
    dire_wins: number
    activity: { week: string; matches: number }[]
  }
}
