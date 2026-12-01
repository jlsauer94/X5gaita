import type { CSSProperties } from 'react'
import type { Hero, Player } from '../types'

export function Avatar({ player, small = false }: { player: Player; small?: boolean }) {
  return (
    <span
      className={`avatar ${small ? 'avatar-small' : ''}`}
      style={{ '--accent': player.color } as CSSProperties}
      aria-hidden="true"
    >
      {player.nickname.slice(0, 2).toUpperCase()}
    </span>
  )
}

export function Emblem({ hero, large = false }: { hero: Hero; large?: boolean }) {
  return (
    <span
      className={`emblem ${large ? 'emblem-large' : ''}`}
      style={{ '--accent': hero.color } as CSSProperties}
      aria-hidden="true"
    >
      <svg viewBox="0 0 60 60" fill="none">
        <path d="M30 5 50 17 46 42 30 55 14 42 10 17Z" fill="currentColor" opacity=".12" />
        <path
          d={
            hero.attribute === 'Força'
              ? 'M20 17h8v12h13v8H28v10l-9-10h-5v-8h6Z'
              : hero.attribute === 'Agilidade'
                ? 'm35 12-17 23h12l-4 14 18-25H31Z'
                : 'm30 12 6 12 13 6-13 6-6 13-6-13-13-6 13-6Z'
          }
          fill="currentColor"
        />
      </svg>
    </span>
  )
}
