import type {
  Book,
  InsightSummary,
  MonthlyInsight,
  ReadingLog,
  SearchResponse,
  Shelf,
  ShelfItem,
  SubjectInsight,
} from './types';

const CATALOG = '/api/catalog';
const TRACKER = '/api/tracker';
const INSIGHTS = '/api/insights';

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === 'string') {
        detail = body.detail;
      }
    } catch {
      /* no json body */
    }
    throw new ApiError(detail, response.status);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export const api = {
  search: (query: string) =>
    request<SearchResponse>(`${CATALOG}/search?q=${encodeURIComponent(query)}`),
  book: (id: number) => request<Book>(`${CATALOG}/books/${id}`),

  shelves: () => request<Shelf[]>(`${TRACKER}/shelves`),
  items: (shelfSlug?: string) =>
    request<ShelfItem[]>(shelfSlug ? `${TRACKER}/items?shelf_slug=${shelfSlug}` : `${TRACKER}/items`),
  item: (id: number) => request<ShelfItem>(`${TRACKER}/items/${id}`),
  addItem: (bookId: number, shelfSlug: string) =>
    request<ShelfItem>(`${TRACKER}/items`, {
      method: 'POST',
      body: JSON.stringify({ book_id: bookId, shelf_slug: shelfSlug }),
    }),
  moveItem: (id: number, shelfSlug: string) =>
    request<ShelfItem>(`${TRACKER}/items/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ shelf_slug: shelfSlug }),
    }),
  removeItem: (id: number) => request<void>(`${TRACKER}/items/${id}`, { method: 'DELETE' }),
  addLog: (shelfItemId: number, logDate: string, pagesRead: number, note?: string) =>
    request<ReadingLog>(`${TRACKER}/logs`, {
      method: 'POST',
      body: JSON.stringify({
        shelf_item_id: shelfItemId,
        log_date: logDate,
        pages_read: pagesRead,
        note: note || null,
      }),
    }),

  summary: () => request<InsightSummary>(`${INSIGHTS}/summary`),
  bySubject: () => request<SubjectInsight[]>(`${INSIGHTS}/by-subject`),
  monthly: () => request<MonthlyInsight[]>(`${INSIGHTS}/monthly`),
};

export function todayIso(): string {
  const now = new Date();
  const offset = now.getTimezoneOffset() * 60_000;
  return new Date(now.getTime() - offset).toISOString().slice(0, 10);
}
