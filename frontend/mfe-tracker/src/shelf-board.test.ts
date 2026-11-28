import { fixture, html } from '@open-wc/testing-helpers';
import { afterEach, describe, expect, it, vi } from 'vitest';

import './shelf-board';
import type { ShelfBoard } from './shelf-board';
import type { Shelf, ShelfItem } from '../../shared/types';

const shelves: Shelf[] = [
  { id: 1, slug: 'want-to-read', name: 'Want to Read', position: 1, item_count: 0, pages_read: 0 },
  { id: 2, slug: 'reading', name: 'Reading', position: 2, item_count: 1, pages_read: 40 },
  { id: 3, slug: 'finished', name: 'Finished', position: 3, item_count: 0, pages_read: 0 },
];

const readingItem: ShelfItem = {
  id: 11,
  shelf_id: 2,
  shelf_slug: 'reading',
  created_at: '2026-11-01T10:00:00+00:00',
  book: {
    id: 7,
    title: 'Dune',
    authors: 'Frank Herbert',
    page_count: 412,
    cover_id: null,
    subjects: ['Fiction'],
  },
  pages_read: 40,
  last_logged_on: '2026-11-04',
  logs: [],
};

const itemWithLogs: ShelfItem = {
  ...readingItem,
  logs: [
    { id: 3, shelf_item_id: 11, log_date: '2026-11-04', pages_read: 25, note: 'Late night' },
    { id: 2, shelf_item_id: 11, log_date: '2026-11-03', pages_read: 15, note: null },
  ],
};

interface Route {
  match: string;
  status?: number;
  body: unknown;
}

function stubFetch(routes: Route[]) {
  const calls: { url: string; init?: RequestInit }[] = [];
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      calls.push({ url, init });
      const route = routes.find((entry) => url.includes(entry.match));
      return new Response(JSON.stringify(route?.body ?? {}), {
        status: route?.status ?? 200,
        headers: { 'Content-Type': 'application/json' },
      });
    }),
  );
  return calls;
}

async function renderBoard(rail = false): Promise<ShelfBoard> {
  const element = await fixture<ShelfBoard>(
    rail ? html`<sg-tracker rail></sg-tracker>` : html`<sg-tracker></sg-tracker>`,
  );
  await element.updateComplete;
  await new Promise((resolve) => setTimeout(resolve, 0));
  await element.updateComplete;
  return element;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('sg-tracker', () => {
  it('lists reading items in rail mode', async () => {
    stubFetch([
      { match: '/api/tracker/shelves', body: shelves },
      { match: '/api/tracker/items', body: [readingItem] },
    ]);

    const element = await renderBoard(true);
    const text = (element.shadowRoot?.textContent ?? '').replace(/\s+/g, ' ');
    expect(text).toContain('Reading');
    expect(text).toContain('Dune');
    expect(text).toContain('40 / 412 pages');
  });

  it('shows an empty message when nothing is in progress', async () => {
    stubFetch([
      { match: '/api/tracker/shelves', body: shelves },
      { match: '/api/tracker/items', body: [] },
    ]);

    const element = await renderBoard(true);
    expect(element.shadowRoot?.textContent).toContain('Nothing in progress');
  });

  it('renders one column per shelf in board mode', async () => {
    stubFetch([
      { match: '/api/tracker/shelves', body: shelves },
      { match: '/api/tracker/items', body: [readingItem] },
    ]);

    const element = await renderBoard();
    const columns = element.shadowRoot?.querySelectorAll('.column') ?? [];
    expect(columns.length).toBe(3);
    expect(columns[1].textContent).toContain('Dune');
  });

  it('opens the detail panel with history when an item is clicked', async () => {
    stubFetch([
      { match: '/api/tracker/shelves', body: shelves },
      { match: '/api/tracker/items/11', body: itemWithLogs },
      { match: '/api/tracker/items', body: [readingItem] },
    ]);

    const element = await renderBoard();
    element.shadowRoot?.querySelector<HTMLButtonElement>('.item')?.click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    await element.updateComplete;

    const detail = element.shadowRoot?.querySelector('.detail');
    expect(detail?.textContent).toContain('Dune');
    expect(detail?.textContent).toContain('2026-11-04');
    expect(detail?.textContent).toContain('Late night');
  });

  it('saves a log and emits log-created', async () => {
    const calls = stubFetch([
      { match: '/api/tracker/shelves', body: shelves },
      { match: '/api/tracker/items/11', body: itemWithLogs },
      { match: '/api/tracker/items', body: [readingItem] },
      {
        match: '/api/tracker/logs',
        status: 201,
        body: { id: 9, shelf_item_id: 11, log_date: '2026-11-05', pages_read: 40, note: null },
      },
    ]);
    const listener = vi.fn();
    window.addEventListener('log-created', listener);

    const element = await renderBoard();
    element.shadowRoot?.querySelector<HTMLButtonElement>('.item')?.click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    await element.updateComplete;

    element.shadowRoot?.querySelector('sg-log-form')?.dispatchEvent(
      new CustomEvent('log-submitted', {
        detail: { shelfItemId: 11, logDate: '2026-11-05', pagesRead: 40, note: '' },
        bubbles: true,
        composed: true,
      }),
    );
    await new Promise((resolve) => setTimeout(resolve, 0));

    const post = calls.find((call) => call.init?.method === 'POST');
    expect(post?.url).toContain('/api/tracker/logs');
    expect(JSON.parse(String(post?.init?.body))).toMatchObject({
      shelf_item_id: 11,
      pages_read: 40,
      log_date: '2026-11-05',
    });
    expect(listener).toHaveBeenCalledOnce();
    window.removeEventListener('log-created', listener);
  });
});
