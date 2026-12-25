import React, { useId, useMemo, useState } from 'react';
import { ArrowDown, ArrowUp, ChevronsUpDown } from 'lucide-react';

export interface ColumnDef<T> {
  key: string;
  label: string;
  type?: 'string' | 'number';
  align?: 'left' | 'right';
  sortable?: boolean;
  sortValue?: (row: T) => string | number;
  render: (row: T) => React.ReactNode;
}

interface Props<T> {
  caption: string;
  rows: T[];
  columns: ColumnDef<T>[];
  rowKey: (row: T) => string | number;
  defaultSortKey?: string;
  defaultSortDir?: 'ascending' | 'descending';
  onRowClick?: (row: T) => void;
  emptyText?: string;
}

const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: 'base' });

export function SortableTable<T>({
  caption,
  rows,
  columns,
  rowKey,
  defaultSortKey,
  defaultSortDir = 'descending',
  onRowClick,
  emptyText = 'No records found.',
}: Props<T>) {
  const captionId = useId();
  const [sortKey, setSortKey] = useState<string | null>(defaultSortKey ?? null);
  const [sortDir, setSortDir] = useState<'ascending' | 'descending'>(defaultSortDir);
  const [announce, setAnnounce] = useState('');

  const handleSort = (col: ColumnDef<T>) => {
    const nextDir: 'ascending' | 'descending' =
      sortKey === col.key ? (sortDir === 'ascending' ? 'descending' : 'ascending') : 'ascending';
    setSortKey(col.key);
    setSortDir(nextDir);
    setAnnounce(`Sorted by ${col.label}, ${nextDir}, ${rows.length} rows`);
  };

  const sortedRows = useMemo(() => {
    if (!sortKey) return rows;
    const col = columns.find((c) => c.key === sortKey);
    if (!col || !col.sortValue) return rows;
    const factor = sortDir === 'ascending' ? 1 : -1;
    return [...rows].sort((a, b) => {
      const va = col.sortValue!(a);
      const vb = col.sortValue!(b);
      if (col.type === 'number') {
        return factor * ((Number(va) || 0) - (Number(vb) || 0));
      }
      return factor * collator.compare(String(va), String(vb));
    });
  }, [rows, columns, sortKey, sortDir]);

  return (
    <div className="qp-table-region rounded-xl border" style={{ borderColor: 'var(--border-subtle)' }} role="region" aria-labelledby={captionId} tabIndex={0}>
      <table className="qp-table">
        <caption id={captionId} className="sr-only">
          {caption}
        </caption>
        <thead>
          <tr>
            {columns.map((col) => {
              const isSorted = sortKey === col.key;
              return (
                <th
                  key={col.key}
                  scope="col"
                  aria-sort={isSorted ? sortDir : undefined}
                  style={{ textAlign: col.align === 'right' ? 'right' : 'left' }}
                >
                  {col.sortable !== false && col.sortValue ? (
                    <button
                      type="button"
                      aria-description="Sortable"
                      onClick={() => handleSort(col)}
                      className={col.align === 'right' ? 'align-right' : ''}
                    >
                      <span>{col.label}</span>
                      <span aria-hidden="true" className="inline-flex opacity-70">
                        {isSorted ? (
                          sortDir === 'ascending' ? <ArrowUp className="w-3 h-3" /> : <ArrowDown className="w-3 h-3" />
                        ) : (
                          <ChevronsUpDown className="w-3 h-3 opacity-45" />
                        )}
                      </span>
                    </button>
                  ) : (
                    col.label
                  )}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {sortedRows.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="text-center py-8 text-xs" style={{ color: 'var(--ink-muted)' }}>
                {emptyText}
              </td>
            </tr>
          ) : (
            sortedRows.map((row) => (
              <tr
                key={rowKey(row)}
                onClick={onRowClick ? () => onRowClick(row) : undefined}
                style={{ cursor: onRowClick ? 'pointer' : 'default' }}
              >
                {columns.map((col) => (
                  <td key={col.key} style={{ textAlign: col.align === 'right' ? 'right' : 'left' }}>
                    {col.render(row)}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
      <div role="status" className="sr-only-live">
        {announce}
      </div>
    </div>
  );
}
