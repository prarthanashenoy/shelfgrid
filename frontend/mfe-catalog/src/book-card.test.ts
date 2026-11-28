import { fixture, html } from '@open-wc/testing-helpers';
import { describe, expect, it, vi } from 'vitest';

import type { BookCard } from './book-card';
import './book-card';
import type { Book } from '../../shared/types';

const book: Book = {
  id: 1,
  external_key: 'OL1W',
  title: 'Dune',
  authors: 'Frank Herbert',
  first_publish_year: 1965,
  page_count: 412,
  subjects: ['Fiction', 'Science Fiction', 'Adventure', 'Epic'],
  cover_id: null,
  description: 'Spice and sandworms.',
  source: 'seed',
};

async function renderCard(data: Book = book): Promise<BookCard> {
  const element = await fixture<BookCard>(html`<sg-book-card></sg-book-card>`);
  element.book = data;
  await element.updateComplete;
  return element;
}

describe('sg-book-card', () => {
  it('renders title, author, year and page count', async () => {
    const element = await renderCard();
    const text = (element.shadowRoot?.textContent ?? '').replace(/\s+/g, ' ');
    expect(text).toContain('Dune');
    expect(text).toContain('Frank Herbert');
    expect(text).toContain('1965');
    expect(text).toContain('412 pages');
  });

  it('shows at most three subject chips', async () => {
    const element = await renderCard();
    const chips = element.shadowRoot?.querySelectorAll('.chips li') ?? [];
    expect(chips.length).toBe(3);
  });

  it('falls back to a placeholder author', async () => {
    const element = await renderCard({ ...book, authors: '' });
    expect(element.shadowRoot?.textContent).toContain('Unknown author');
  });

  it('emits book-selected when clicked', async () => {
    const element = await renderCard();
    const listener = vi.fn();
    element.addEventListener('book-selected', listener);

    element.shadowRoot?.querySelector<HTMLElement>('.card')?.click();

    expect(listener).toHaveBeenCalledOnce();
    const event = listener.mock.calls[0][0] as CustomEvent<{ book: Book }>;
    expect(event.detail.book.title).toBe('Dune');
  });

  it('reflects the selected attribute', async () => {
    const element = await renderCard();
    element.selected = true;
    await element.updateComplete;
    expect(element.hasAttribute('selected')).toBe(true);
  });
});
