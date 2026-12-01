import * as Dialog from '@radix-ui/react-dialog'
import { useRef } from 'react'
import { X, Trophy, Clock3 } from 'lucide-react'
import type { Dataset, Match } from '../types'
import { date, duration, number } from '../lib'
import { Emblem } from './Emblem'

export function MatchDialog({
  match,
  data,
  close,
}: {
  match: Match | null
  data: Dataset
  close: () => void
}) {
  const opener = useRef<HTMLElement | null>(null)
  return (
    <Dialog.Root
      open={match !== null}
      onOpenChange={(open) => {
        if (!open) close()
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="dialog-overlay" />
        <Dialog.Content
          className="dialog-content"
          onOpenAutoFocus={() => {
            opener.current = document.activeElement as HTMLElement | null
          }}
          onCloseAutoFocus={(event) => {
            event.preventDefault()
            opener.current?.focus()
          }}
        >
          <Dialog.Close className="icon-button dialog-close" aria-label="Fechar detalhes">
            <X size={20} />
          </Dialog.Close>
          <span className="eyebrow">PARTIDA DE DEMONSTRAÇÃO</span>
          <Dialog.Title className="dialog-title">
            {match?.id.replace('demo-m', 'NQS #')}
          </Dialog.Title>
          <Dialog.Description className="muted">
            Dados sintéticos para testar a plataforma. Não representam uma partida real.
          </Dialog.Description>
          {match && (
            <>
              <div className="match-meta">
                <span>
                  <Trophy size={16} /> Vitória {match.winner === 'radiant' ? 'Radiant' : 'Dire'}
                </span>
                <span>
                  <Clock3 size={16} /> {duration(match.duration_seconds)}
                </span>
                <span>{date(match.started_at, true)} · Cuiabá</span>
              </div>
              {(['radiant', 'dire'] as const).map((side) => (
                <section key={side} className="scoreboard">
                  <h3 className={side === 'radiant' ? 'positive' : 'red'}>
                    {side === 'radiant' ? 'Radiant' : 'Dire'}{' '}
                    <span>{match.winner === side ? 'VITÓRIA' : 'DERROTA'}</span>
                  </h3>
                  <div className="table-scroll">
                    <table>
                      <thead>
                        <tr>
                          <th>Jogador / Herói</th>
                          <th>K</th>
                          <th>D</th>
                          <th>A</th>
                          <th>Patrimônio</th>
                        </tr>
                      </thead>
                      <tbody>
                        {match.participants
                          .filter((p) => p.side === side)
                          .map((p) => {
                            const hero = data.heroes.find((h) => h.id === p.hero_id)!
                            return (
                              <tr key={p.player_id}>
                                <td>
                                  <div className="identity">
                                    <Emblem hero={hero} />
                                    <span>
                                      {
                                        data.players.find((player) => player.id === p.player_id)
                                          ?.nickname
                                      }
                                      <small>{hero.name}</small>
                                    </span>
                                  </div>
                                </td>
                                <td>{p.kills}</td>
                                <td>{p.deaths}</td>
                                <td>{p.assists}</td>
                                <td className="gold">{number(p.net_worth)}</td>
                              </tr>
                            )
                          })}
                      </tbody>
                    </table>
                  </div>
                </section>
              ))}
              <div className="draft-note">
                <strong>Bans</strong>
                <p>
                  {match.bans === null
                    ? 'Dados de bans indisponíveis nesta partida sintética.'
                    : match.bans
                        .map((id) => data.heroes.find((h) => h.id === id)?.name)
                        .join(' · ')}
                </p>
              </div>
            </>
          )}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
