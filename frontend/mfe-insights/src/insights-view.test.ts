import { fixture, html } from '@open-wc/testing-helpers';
import { afterEach, describe, expect, it, vi } from 'vitest';

import './insights-view';
import type { InsightsView } from './insights-view';

const summary = {
  total_books_finished: 12,
  total_pages_read: 1814,
  books_tracked: 30,
  pages_last_7_days: 190,
  log_entries: 60,
};

const monthly = [
  { month: '2026-09', pages: 349, entries: 12 },
  { month: '2026-10', pages: 516, entries: 18 },
];

const subjects = [
  { subject: 'Classics', books: 24, pages: 900 },
  { subject: 'Fiction', books: 21, pages: 780 },
];

function stubFetch() {
  const calls: string[] = [];
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      calls.push(url);
      const body = url.includes('/summary')
        ? summary
        : url.includes('/by-subject')
          ? subjects
          : monthly;
      return new Response(JSON.stringify(body), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      });
    }),
  );
  return calls;
}

async function flush(element: InsightsView): Promise<void> {
  for (let i = 0; i < 3; i += 1) {
    await new Promise((resolve) => setTimeout(resolve, 5));
    await element.updateComplete;
  }
  const children = Array.from(element.shadowRoot?.querySelectorAll('*') ?? []);
  await Promise.all(
    children.filter((node) => 'updateComplete' in node).map((node) => node.updateComplete),
  );
}

async function renderInsights(): Promise<InsightsView> {
  const element = await fixture<InsightsView>(html`<sg-insights></sg-insights>`);
  await flush(element);
  return element;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('sg-insights', () => {
  it('renders the four summary cards', async () => {
    stubFetch();
    const element = await renderInsights();
    const cards = Array.from(element.shadowRoot?.querySelectorAll('sg-stat-card') ?? []);
    expect(cards.length).toBe(4);
    const text = cards.map((card) => card.shadowRoot?.textContent ?? '').join(' ');
    expect(text).toContain('Books finished');
    expect(text).toContain('1,814');
    expect(text).toContain('190');
  });

  it('renders a bar chart per breakdown', async () => {
    stubFetch();
    const element = await renderInsights();
    const charts = Array.from(element.shadowRoot?.querySelectorAll('sg-bar-chart') ?? []);
    expect(charts.length).toBe(2);
    expect(charts[0].shadowRoot?.textContent).toContain('Sep 26');
    expect(charts[1].shadowRoot?.textContent).toContain('Classics');
  });

  it('reloads when a reading log is created elsewhere', async () => {
    const calls = stubFetch();
    const element = await renderInsights();
    const before = calls.length;

    window.dispatchEvent(new CustomEvent('log-created', { detail: { pages: 40 } }));
    await flush(element);

    expect(calls.length).toBeGreaterThan(before);
  });

  it('reloads when a book is added elsewhere', async () => {
    const calls = stubFetch();
    const element = await renderInsights();
    const before = calls.length;

    window.dispatchEvent(new CustomEvent('book-added', { detail: {} }));
    await flush(element);

    expect(calls.length).toBeGreaterThan(before);
  });

  it('shows an error message when the stats call fails', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response('{"detail":"boom"}', { status: 500 })),
    );
    const element = await renderInsights();
    expect(element.shadowRoot?.querySelector('.error')?.textContent).toContain(
      'Could not load reading stats',
    );
  });
});
