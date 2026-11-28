import { fixture, html } from '@open-wc/testing-helpers';
import { afterEach, describe, expect, it, vi } from 'vitest';

import './catalog-view';
import type { CatalogView } from './catalog-view';
import type { Book, Shelf } from '../../shared/types';

const book: Book = {
  id: 7,
  external_key: 'seed:dune',
  title: 'Dune',
  authors: 'Frank Herbert',
  first_publish_year: 1965,
  page_count: 412,
  subjects: ['Fiction', 'Science Fiction'],
  cover_id: null,
  description: 'Paul Atreides arrives on Arrakis.',
  source: 'seed',
};

const shelves: Shelf[] = [
  { id: 1, slug: 'want-to-read', name: 'Want to Read', position: 1, item_count: 0, pages_read: 0 },
  { id: 2, slug: 'reading', name: 'Reading', position: 2, item_count: 0, pages_read: 0 },
  { id: 3, slug: 'finished', name: 'Finished', position: 3, item_count: 0, pages_read: 0 },
];

interface Route {
  match: string;
  status?: number;
  body: unknown;
}

function stubFetch(routes: Route[]) {
  const calls: { url: string; init?: RequestInit }[] = [];
  const mock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    calls.push({ url, init });
    const route = routes.find((entry) => url.includes(entry.match));
    const status = route ? (route.status ?? 200) : 404;
    return new Response(JSON.stringify(route?.body ?? { detail: 'not found' }), {
      status,
      headers: { 'Content-Type': 'application/json' },
    });
  });
  vi.stubGlobal('fetch', mock);
  return calls;
}

async function flush(element: CatalogView): Promise<void> {
  for (let i = 0; i < 3; i += 1) {
    await new Promise((resolve) => setTimeout(resolve, 5));
    await element.updateComplete;
  }
  const cards = Array.from(element.shadowRoot?.querySelectorAll('sg-book-card') ?? []);
  await Promise.all(cards.map((card) => card.updateComplete));
}

async function renderCatalog(): Promise<CatalogView> {
  const element = await fixture<CatalogView>(html`<sg-catalog></sg-catalog>`);
  await flush(element);
  return element;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('sg-catalog', () => {
  it('renders a card per search result', async () => {
    stubFetch([
      { match: '/api/tracker/shelves', body: shelves },
      { match: '/api/catalog/search', body: { query: 'dune', source: 'seed', results: [book] } },
    ]);

    const element = await renderCatalog();
    const cards = element.shadowRoot?.querySelectorAll('sg-book-card') ?? [];
    expect(cards.length).toBe(1);
    expect(element.shadowRoot?.textContent).toContain('1 results');
    expect(element.shadowRoot?.textContent).toContain('local catalog');
  });

  it('opens the detail drawer when a card is selected', async () => {
    stubFetch([
      { match: '/api/tracker/shelves', body: shelves },
      { match: '/api/catalog/search', body: { query: 'dune', source: 'seed', results: [book] } },
    ]);

    const element = await renderCatalog();
    element.shadowRoot?.querySelector('sg-book-card')?.dispatchEvent(
      new CustomEvent('book-selected', { detail: { book }, bubbles: true, composed: true }),
    );
    await flush(element);

    const drawer = element.shadowRoot?.querySelector('.drawer');
    expect(drawer).toBeTruthy();
    expect(drawer?.textContent).toContain('Paul Atreides arrives on Arrakis.');
    expect(drawer?.querySelectorAll('option').length).toBe(3);
  });

  it('posts the book to the chosen shelf and emits book-added', async () => {
    const calls = stubFetch([
      { match: '/api/tracker/shelves', body: shelves },
      { match: '/api/catalog/search', body: { query: 'dune', source: 'seed', results: [book] } },
      { match: '/api/tracker/items', status: 201, body: { id: 11, shelf_slug: 'reading' } },
    ]);
    const listener = vi.fn();
    window.addEventListener('book-added', listener);

    const element = await renderCatalog();
    element.shadowRoot?.querySelector('sg-book-card')?.dispatchEvent(
      new CustomEvent('book-selected', { detail: { book }, bubbles: true, composed: true }),
    );
    await flush(element);

    element.shadowRoot?.querySelector<HTMLButtonElement>('.primary')?.click();
    await flush(element);

    const post = calls.find((call) => call.init?.method === 'POST');
    expect(post?.url).toContain('/api/tracker/items');
    expect(JSON.parse(String(post?.init?.body))).toEqual({ book_id: 7, shelf_slug: 'reading' });
    expect(listener).toHaveBeenCalledOnce();
    window.removeEventListener('book-added', listener);
  });

  it('shows the API error message when a book is already shelved', async () => {
    stubFetch([
      { match: '/api/tracker/shelves', body: shelves },
      { match: '/api/catalog/search', body: { query: 'dune', source: 'seed', results: [book] } },
      { match: '/api/tracker/items', status: 400, body: { detail: 'book is already on a shelf' } },
    ]);

    const element = await renderCatalog();
    element.shadowRoot?.querySelector('sg-book-card')?.dispatchEvent(
      new CustomEvent('book-selected', { detail: { book }, bubbles: true, composed: true }),
    );
    await flush(element);
    element.shadowRoot?.querySelector<HTMLButtonElement>('.primary')?.click();
    await flush(element);

    expect(element.shadowRoot?.querySelector('.notice')?.textContent).toContain(
      'already on a shelf',
    );
  });

  it('renders an empty state when nothing matches', async () => {
    stubFetch([
      { match: '/api/tracker/shelves', body: shelves },
      { match: '/api/catalog/search', body: { query: 'zzz', source: 'seed', results: [] } },
    ]);

    const element = await renderCatalog();
    expect(element.shadowRoot?.textContent).toContain('No books matched');
  });
});
