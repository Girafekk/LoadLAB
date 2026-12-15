"use client";

import Link from "next/link";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { searchCourse, type SearchResult } from "@/lib/api";

export function SearchPage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [total, setTotal] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(0);
  const [activeQuery, setActiveQuery] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");
  const pageCount = Math.max(1, Math.ceil((total ?? 0) / 50));
  const shownResults = typeFilter === "all" ? results : results.filter((item) => item.type === typeFilter);
  const resultTypes = Array.from(new Set(results.map((item) => item.type)));

  async function runSearch(text: string, nextPage: number) {
    setError(null);
    try {
      const data = await searchCourse(text, nextPage * 50, 50);
      setResults(data.results);
      setTypeFilter("all");
      setTotal(data.total);
    } catch {
      setError("Не удалось выполнить поиск.");
    }
  }

  function submit(event: React.FormEvent) {
    event.preventDefault();
    const text = query.trim();
    if (text.length < 2) return;
    setActiveQuery(text);
    setPage(0);
    void runSearch(text, 0);
  }

  return (
    <div>
      <form onSubmit={submit} className="flex flex-col gap-2 sm:flex-row">
        <label htmlFor="search-query" className="sr-only">Поиск по курсу</label>
        <input
          id="search-query"
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Например, p95, корреляция, JMeter"
          className="h-10 min-w-0 flex-1 rounded-lg border border-input bg-background px-3 text-sm"
        />
        <Button type="submit">Найти</Button>
      </form>
      {total !== null ? (
        <>
          <p role="status" className="mt-3 text-sm text-muted-foreground">
            Всего найдено: {total} · страница {page + 1} из {pageCount} · показано {shownResults.length} из {results.length}
          </p>
          <label className="mt-3 block text-sm" htmlFor="search-type">
            Тип на этой странице
            <select
              id="search-type"
              value={typeFilter}
              onChange={(event) => setTypeFilter(event.target.value)}
              className="ml-2 h-9 rounded-lg border border-input bg-background px-2 text-sm"
            >
              <option value="all">Все</option>
              {resultTypes.map((type) => (
                <option key={type} value={type}>{type}</option>
              ))}
            </select>
          </label>
          <div className="mt-3 flex gap-2">
            <Button
              size="sm"
              variant="outline"
              disabled={page === 0}
              onClick={() => {
                const next = page - 1;
                setPage(next);
                void runSearch(activeQuery, next);
              }}
            >
              ← Назад
            </Button>
            <Button
              size="sm"
              variant="outline"
              disabled={page + 1 >= pageCount}
              onClick={() => {
                const next = page + 1;
                setPage(next);
                void runSearch(activeQuery, next);
              }}
            >
              Вперёд →
            </Button>
          </div>
        </>
      ) : null}
      {error ? <p role="alert" className="mt-3 text-sm text-destructive">{error}</p> : null}
      <ul className="mt-4 space-y-2">
        {shownResults.map((item) => (
          <li key={`${item.url}-${item.title}`}>
            <Link href={item.url} className="block rounded-lg border bg-card p-4 hover:bg-muted">
              <span className="text-xs font-medium text-brand">{item.type}</span>
              <span className="mt-1 block font-medium">{item.title}</span>
              <span className="mt-1 block text-xs text-muted-foreground">{item.context}</span>
            </Link>
          </li>
        ))}
      </ul>
      {total !== null && pageCount > 1 ? (
        <div className="mt-4 flex gap-2">
          <Button
            size="sm"
            variant="outline"
            disabled={page === 0}
            onClick={() => {
              const next = page - 1;
              setPage(next);
              void runSearch(activeQuery, next);
            }}
          >
            ← Назад
          </Button>
          <Button
            size="sm"
            variant="outline"
            disabled={page + 1 >= pageCount}
            onClick={() => {
              const next = page + 1;
              setPage(next);
              void runSearch(activeQuery, next);
            }}
          >
            Вперёд →
          </Button>
        </div>
      ) : null}
    </div>
  );
}
