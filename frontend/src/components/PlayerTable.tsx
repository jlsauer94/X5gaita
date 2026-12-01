import { useMemo, useState } from 'react'
import {
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  useReactTable,
  type ColumnDef,
  type SortingState,
} from '@tanstack/react-table'
import { ListFilter } from 'lucide-react'
import type { Dataset, Player, PlayerSummary } from '../types'
import { number, percent } from '../lib'
import { Avatar } from './Emblem'

type Row = Player & PlayerSummary

export function Form({ values }: { values: boolean[] }) {
  return (
    <span
      className="form-results"
      aria-label={values.map((v) => (v ? 'Vitória' : 'Derrota')).join(', ')}
    >
      {values.map((win, index) => (
        <span key={index} className={win ? 'form-win' : 'form-loss'} aria-hidden="true">
          {win ? 'V' : 'D'}
        </span>
      ))}
    </span>
  )
}

export function PlayerTable({
  data,
  players,
  onSelect,
}: {
  data: Dataset
  players: Player[]
  onSelect: (id: string) => void
}) {
  const [sorting, setSorting] = useState<SortingState>([{ id: 'wins', desc: true }])
  const rows = useMemo<Row[]>(
    () =>
      players.map((p) => ({ ...p, ...data.player_summaries.find((s) => s.player_id === p.id)! })),
    [players, data.player_summaries],
  )
  const columns = useMemo<ColumnDef<Row>[]>(
    () => [
      {
        accessorKey: 'nickname',
        header: 'Jogador',
        cell: ({ row }) => (
          <button className="player-link" onClick={() => onSelect(row.original.id)}>
            <Avatar player={row.original} />
            <span>
              {row.original.nickname}
              <small>
                {data.heroes.find((h) => h.id === row.original.favorite_hero_id)?.name ??
                  'Sem herói favorito'}
              </small>
            </span>
          </button>
        ),
      },
      { accessorKey: 'matches', header: 'Partidas' },
      {
        accessorKey: 'wins',
        header: 'Vitórias',
        cell: (info) => <span className="positive">{String(info.getValue())}</span>,
      },
      {
        accessorKey: 'win_rate',
        header: 'Win rate',
        cell: ({ row }) => (
          <div className="win-rate">
            <span>{percent(row.original.win_rate)}</span>
            <span className="progress">
              <i style={{ width: `${row.original.win_rate ?? 0}%` }} />
            </span>
          </div>
        ),
      },
      {
        accessorKey: 'kda',
        header: 'KDA agregado',
        cell: ({ row }) => <strong>{number(row.original.kda, 2)}</strong>,
      },
      {
        accessorKey: 'recent_results',
        header: 'Últimas 5',
        enableSorting: false,
        cell: ({ row }) => <Form values={row.original.recent_results} />,
      },
    ],
    [data.heroes, onSelect],
  )
  const table = useReactTable({
    data: rows,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  })
  return (
    <div className="table-scroll">
      <table className="players-table">
        <thead>
          {table.getHeaderGroups().map((group) => (
            <tr key={group.id}>
              {group.headers.map((header) => (
                <th
                  key={header.id}
                  aria-sort={
                    header.column.getIsSorted() === 'asc'
                      ? 'ascending'
                      : header.column.getIsSorted() === 'desc'
                        ? 'descending'
                        : 'none'
                  }
                >
                  {header.column.getCanSort() ? (
                    <button onClick={header.column.getToggleSortingHandler()}>
                      {flexRender(header.column.columnDef.header, header.getContext())}
                      <ListFilter size={13} />
                    </button>
                  ) : (
                    flexRender(header.column.columnDef.header, header.getContext())
                  )}
                </th>
              ))}
            </tr>
          ))}
        </thead>
        <tbody>
          {table.getRowModel().rows.map((row) => (
            <tr key={row.id}>
              {row.getVisibleCells().map((cell) => (
                <td key={cell.id}>{flexRender(cell.column.columnDef.cell, cell.getContext())}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {rows.length === 0 && (
        <p className="empty-inline">Nenhum jogador encontrado. Tente outro nome ou alias.</p>
      )}
    </div>
  )
}
