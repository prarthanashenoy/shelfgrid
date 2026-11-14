import { LitElement, html, nothing, unsafeCSS } from 'lit';
import { customElement, state } from 'lit/decorators.js';

import { ApiError, api } from '../../shared/api';
import type { Book, Shelf } from '../../shared/types';
import './book-card';
import styles from './catalog-view.scss?inline';

@customElement('sg-catalog')
export class CatalogView extends LitElement {
  static override styles = unsafeCSS(styles);

  @state() private results: Book[] = [];

  @state() private source: 'openlibrary' | 'seed' | null = null;

  @state() private status: 'idle' | 'loading' | 'ready' | 'error' = 'idle';

  @state() private errorMessage = '';

  @state() private selected: Book | null = null;

  @state() private shelves: Shelf[] = [];

  @state() private chosenShelf = 'reading';

  @state() private notice = '';

  private searchSeq = 0;

  override connectedCallback(): void {
    super.connectedCallback();
    void this.loadShelves();
    void this.search('dune');
  }

  private async loadShelves(): Promise<void> {
    try {
      this.shelves = await api.shelves();
    } catch {
      this.shelves = [];
    }
  }

  private async search(query: string): Promise<void> {
    const trimmed = query.trim();
    if (!trimmed) {
      return;
    }
    // Two searches can be in flight when the user types over the initial query;
    // only the newest one is allowed to write to state.
    const seq = (this.searchSeq += 1);
    this.status = 'loading';
    this.errorMessage = '';
    try {
      const response = await api.search(trimmed);
      if (seq !== this.searchSeq) {
        return;
      }
      this.results = response.results;
      this.source = response.source;
      this.status = 'ready';
    } catch (error) {
      if (seq !== this.searchSeq) {
        return;
      }
      this.status = 'error';
      this.errorMessage = error instanceof ApiError ? error.message : 'Search failed';
    }
  }

  private onSearchSubmit(event: Event): void {
    event.preventDefault();
    const input = this.renderRoot.querySelector<HTMLInputElement>('#search-input');
    if (input) {
      void this.search(input.value);
    }
  }

  private onBookSelected(event: CustomEvent<{ book: Book }>): void {
    this.selected = event.detail.book;
    this.notice = '';
    const firstShelf = this.shelves.find((shelf) => shelf.slug === 'reading');
    this.chosenShelf = firstShelf?.slug ?? this.shelves[0]?.slug ?? 'reading';
  }

  private closeDrawer(): void {
    this.selected = null;
    this.notice = '';
  }

  private async addToShelf(): Promise<void> {
    const book = this.selected;
    if (!book) {
      return;
    }
    try {
      const item = await api.addItem(book.id, this.chosenShelf);
      const shelfName = this.shelves.find((shelf) => shelf.slug === this.chosenShelf)?.name ?? 'shelf';
      this.notice = `On your ${shelfName} shelf`;
      window.dispatchEvent(
        new CustomEvent('book-added', {
          detail: { item, title: book.title, shelfName },
        }),
      );
      void this.loadShelves();
    } catch (error) {
      this.notice = error instanceof ApiError ? error.message : 'Could not add this book';
    }
  }

  override render() {
    return html`
      <section class="catalog">
        <div class="head">
          <div>
            <h2>Find a book</h2>
            <p class="sub">Search Open Library by title or author.</p>
          </div>
          <form @submit=${this.onSearchSubmit}>
            <label class="sr-only" for="search-input">Search books</label>
            <input
              id="search-input"
              type="search"
              name="q"
              placeholder="Title or author"
              autocomplete="off"
              value="dune"
            />
            <button type="submit">Search</button>
          </form>
        </div>

        ${this.renderStatus()}

        <div class="grid">
          ${this.results.map(
            (book) => html`
              <sg-book-card
                .book=${book}
                ?selected=${this.selected?.id === book.id}
                @book-selected=${this.onBookSelected}
              ></sg-book-card>
            `,
          )}
        </div>
      </section>

      <div class="overlay">${this.selected ? this.renderDrawer(this.selected) : nothing}</div>
    `;
  }

  private renderStatus() {
    if (this.status === 'loading') {
      return html`<p class="status">Searching…</p>`;
    }
    if (this.status === 'error') {
      return html`<p class="status error">${this.errorMessage}</p>`;
    }
    if (this.status === 'ready' && this.results.length === 0) {
      return html`<p class="status">No books matched that search.</p>`;
    }
    if (this.status === 'ready') {
      return html`
        <p class="status">
          ${this.results.length} results
          <span class="dot">·</span>
          ${this.source === 'seed' ? 'local catalog' : 'Open Library'}
        </p>
      `;
    }
    return nothing;
  }

  private renderDrawer(book: Book) {
    return html`
      <div class="backdrop" @click=${this.closeDrawer}></div>
      <aside class="drawer">
        <div class="drawer-head">
          <span class="eyebrow">Book detail</span>
          <button class="close" @click=${this.closeDrawer} aria-label="Close detail">×</button>
        </div>
        <h2>${book.title}</h2>
        <p class="authors">${book.authors || 'Unknown author'}</p>
        <dl class="facts">
          <div><dt>First published</dt><dd>${book.first_publish_year ?? 'unknown'}</dd></div>
          <div><dt>Pages</dt><dd>${book.page_count ?? 'unknown'}</dd></div>
          <div><dt>Source</dt><dd>${book.source}</dd></div>
        </dl>
        <p class="description">${book.description ?? 'No description stored for this title yet.'}</p>
        <ul class="chips">
          ${book.subjects.map((subject) => html`<li>${subject}</li>`)}
        </ul>

        <div class="add-row">
          <label for="shelf-choice">Add to shelf</label>
          <select id="shelf-choice" @change=${this.onShelfChange}>
            ${this.shelves.map(
              (shelf) => html`
                <option value=${shelf.slug} ?selected=${shelf.slug === this.chosenShelf}>
                  ${shelf.name}
                </option>
              `,
            )}
          </select>
          <button class="primary" @click=${this.addToShelf}>Add to shelf</button>
        </div>
        ${this.notice ? html`<p class="notice">${this.notice}</p>` : nothing}
      </aside>
    `;
  }

  private onShelfChange(event: Event): void {
    this.chosenShelf = (event.target as HTMLSelectElement).value;
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'sg-catalog': CatalogView;
  }
}
