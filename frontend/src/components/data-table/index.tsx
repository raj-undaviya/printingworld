"use client";
import { useState, type ReactNode } from "react";
import {
  flexRender,
  getCoreRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  useReactTable,
  type ColumnDef,
  type SortingState,
  type ColumnFiltersState,
  type PaginationState,
  type RowSelectionState,
  type OnChangeFn,
} from "@tanstack/react-table";
import { ArrowUpDown, ArrowUp, ArrowDown } from "lucide-react";
import { SearchInput, Select, Checkbox } from "../forms";
import { Button } from "../ui";
import { EmptyState, ErrorState, LoadingState } from "../feedback";

export type TableQuery = {
  pagination: PaginationState;
  sorting: SortingState;
  globalFilter: string;
  columnFilters: ColumnFiltersState;
};
type Filter = { id: string; label: string; options: string[] };
type TableProps<T> = {
  label: string;
  rows: T[];
  columns: ColumnDef<T>[];
  getRowId: (row: T) => string;
  filters?: Filter[];
  actions?: (row: T) => ReactNode;
  loading?: boolean;
  error?: string;
  retry?: () => void;
  pageSize?: number;
  selection?: RowSelectionState;
  onSelectionChange?: OnChangeFn<RowSelectionState>;
  server?: {
    query: TableQuery;
    onChange: (query: TableQuery) => void;
    total: number;
  };
};
export function TableToolbar({ children }: { children: ReactNode }) {
  return <div className="flex flex-wrap gap-2 items-center">{children}</div>;
}
export function TableFilters({
  filter,
  value,
  onChange,
}: {
  filter: Filter;
  value: string;
  onChange: (v: string) => void;
}) {
  return (
    <Select
      aria-label={filter.label}
      className="w-auto max-w-full"
      options={[
        { label: "All " + filter.label, value: "" },
        ...filter.options.map((v) => ({ label: v, value: v })),
      ]}
      value={value}
      onChange={(e) => onChange(e.target.value)}
    />
  );
}
export function TablePagination({
  page,
  pages,
  onChange,
}: {
  page: number;
  pages: number;
  onChange: (page: number) => void;
}) {
  return (
    <div className="flex flex-wrap gap-2 items-center justify-end text-label-lg">
      <span>
        Page {page + 1} of {pages}
      </span>
      <Button
        variant="secondary"
        disabled={!page}
        onClick={() => onChange(page - 1)}
      >
        Previous
      </Button>
      <Button
        variant="secondary"
        disabled={page + 1 >= pages}
        onClick={() => onChange(page + 1)}
      >
        Next
      </Button>
    </div>
  );
}
export function DataTable<T>({
  label,
  rows,
  columns,
  getRowId,
  filters = [],
  actions,
  pageSize = 10,
  selection,
  onSelectionChange,
  server,
  loading,
  error,
  retry,
}: TableProps<T>) {
  const [local, setLocal] = useState<TableQuery>({
    pagination: { pageIndex: 0, pageSize },
    sorting: [],
    globalFilter: "",
    columnFilters: [],
  });
  const query = server?.query ?? local;
  function change<K extends keyof TableQuery>(
    key: K,
  ): OnChangeFn<TableQuery[K]> {
    return (update) => {
      const value = typeof update === "function" ? update(query[key]) : update;
      const next = { ...query, [key]: value };
      if (key !== "pagination")
        next.pagination = { ...query.pagination, pageIndex: 0 };
      if (server) server.onChange(next);
      else setLocal(next);
    };
  }
  // TanStack exposes mutable accessors, so this component must render without compiler memoization.
  // eslint-disable-next-line react-hooks/incompatible-library
  const table = useReactTable({
    data: rows,
    columns,
    getRowId,
    state: { ...query, rowSelection: selection ?? {} },
    onRowSelectionChange: onSelectionChange,
    onPaginationChange: change("pagination"),
    onSortingChange: change("sorting"),
    onGlobalFilterChange: change("globalFilter"),
    onColumnFiltersChange: change("columnFilters"),
    manualSorting: !!server,
    manualPagination: !!server,
    manualFiltering: !!server,
    rowCount: server?.total,
    autoResetPageIndex: false,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
  });
  const visible = table.getRowModel().rows;
  const pages = table.getPageCount();
  return (
    <div className="min-w-0 space-y-3">
      <TableToolbar>
        <SearchInput
          className="max-w-xs"
          placeholder="Search"
          aria-label={"Search " + label}
          value={query.globalFilter}
          onChange={(e) => table.setGlobalFilter(e.target.value)}
        />
        {filters.map((filter) => {
          const column = table.getColumn(filter.id);
          return (
            <TableFilters
              key={filter.id}
              filter={filter}
              value={String(column?.getFilterValue() ?? "")}
              onChange={(v) => column?.setFilterValue(v)}
            />
          );
        })}
      </TableToolbar>
      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState message={error} retry={retry} />
      ) : !visible.length ? (
        <EmptyState
          action={
            query.pagination.pageIndex > 0 ? (
              <Button onClick={() => table.setPageIndex(0)}>First page</Button>
            ) : undefined
          }
        />
      ) : (
        <>
          <div
            role="region"
            aria-label={label}
            tabIndex={0}
            className="overflow-x-auto rounded-card border"
          >
            <table className="w-full text-left whitespace-nowrap tabular-nums">
              <caption className="sr-only">{label}</caption>
              <thead className="bg-muted text-label-md text-muted-foreground">
                {table.getHeaderGroups().map((group) => (
                  <tr key={group.id}>
                    {onSelectionChange && (
                      <th scope="col" className="px-3">
                        <Checkbox
                          aria-label="Select current page"
                          checked={table.getIsAllPageRowsSelected()}
                          ref={(el) => {
                            if (el)
                              el.indeterminate =
                                table.getIsSomePageRowsSelected();
                          }}
                          onChange={table.getToggleAllPageRowsSelectedHandler()}
                        />
                      </th>
                    )}
                    {group.headers.map((header) => {
                      const col = header.column;
                      const sort = col.getIsSorted();
                      const SortIcon =
                        sort === "asc"
                          ? ArrowUp
                          : sort === "desc"
                            ? ArrowDown
                            : ArrowUpDown;
                      const title = flexRender(
                        col.columnDef.header,
                        header.getContext(),
                      );
                      return (
                        <th
                          key={header.id}
                          colSpan={header.colSpan}
                          scope="col"
                          aria-sort={
                            sort
                              ? sort === "asc"
                                ? "ascending"
                                : "descending"
                              : undefined
                          }
                          className="px-4 font-medium h-row"
                        >
                          {header.isPlaceholder ? null : col.getCanSort() ? (
                            <button
                              className="flex items-center gap-2 min-h-11"
                              onClick={col.getToggleSortingHandler()}
                            >
                              {title}
                              <SortIcon />
                            </button>
                          ) : (
                            title
                          )}
                        </th>
                      );
                    })}
                    {actions && (
                      <th className="px-4" scope="col">
                        Actions
                      </th>
                    )}
                  </tr>
                ))}
              </thead>
              <tbody>
                {visible.map((row) => (
                  <tr
                    key={row.id}
                    className="h-row border-t hover:bg-hover aria-selected:bg-selected"
                    aria-selected={row.getIsSelected()}
                  >
                    {onSelectionChange && (
                      <td className="px-3">
                        <Checkbox
                          aria-label={"Select " + row.id}
                          checked={row.getIsSelected()}
                          onChange={row.getToggleSelectedHandler()}
                        />
                      </td>
                    )}
                    {row.getVisibleCells().map((cell) => (
                      <td className="px-4 py-2.5" key={cell.id}>
                        {flexRender(
                          cell.column.columnDef.cell,
                          cell.getContext(),
                        )}
                      </td>
                    ))}
                    {actions && (
                      <td className="px-4">{actions(row.original)}</td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <TablePagination
            page={query.pagination.pageIndex}
            pages={pages}
            onChange={table.setPageIndex}
          />
        </>
      )}
    </div>
  );
}
