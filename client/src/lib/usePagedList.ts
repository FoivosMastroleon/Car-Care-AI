import { useCallback, useEffect, useRef, useState } from "react";
import type { Page } from "@/types";

export const PAGE_SIZE = 20;

type FetchPage<T> = (page: number, pageSize: number) => Promise<Page<T>>;

/**
 * A list that loads 20 items at a time with a "Load more" button.
 * `reload` refetches every page already on screen, so after an edit or delete
 * the user keeps their place instead of being thrown back to the first 20 items.
 */
export const usePagedList = <T>(fetchPage: FetchPage<T>, key: string) => {
  const [items, setItems] = useState<T[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchRef = useRef(fetchPage);
  fetchRef.current = fetchPage;
  const pagesLoaded = useRef(0);
  // Each load gets a number; a response that arrives after a newer load started is ignored.
  const requestId = useRef(0);

  const loadPages = useCallback(async (count: number) => {
    const id = ++requestId.current;
    const pages = await Promise.all(
      Array.from({ length: count }, (_, index) => fetchRef.current(index + 1, PAGE_SIZE))
    );
    if (id !== requestId.current) return;
    setItems(pages.flatMap((page) => page.items));
    setTotal(pages[pages.length - 1].total);
    pagesLoaded.current = count;
  }, []);

  const run = useCallback(async (task: () => Promise<void>) => {
    setError(null);
    try {
      await task();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load");
    }
  }, []);

  // A new key (e.g. another vehicle) starts the list over from the first page.
  useEffect(() => {
    setLoading(true);
    setItems([]);
    run(() => loadPages(1)).finally(() => setLoading(false));
  }, [key, run, loadPages]);

  const reload = useCallback(() => run(() => loadPages(Math.max(pagesLoaded.current, 1))), [run, loadPages]);

  const loadMore = useCallback(async () => {
    setLoadingMore(true);
    await run(async () => {
      const id = requestId.current;
      const next = await fetchRef.current(pagesLoaded.current + 1, PAGE_SIZE);
      if (id !== requestId.current) return;
      setItems((current) => [...current, ...next.items]);
      setTotal(next.total);
      pagesLoaded.current += 1;
    });
    setLoadingMore(false);
  }, [run]);

  return { items, total, loading, loadingMore, error, hasMore: items.length < total, loadMore, reload };
};
