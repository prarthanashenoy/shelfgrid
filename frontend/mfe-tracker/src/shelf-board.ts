import { LitElement, html, nothing, unsafeCSS } from 'lit';
import { customElement, property, state } from 'lit/decorators.js';

import { ApiError, api } from '../../shared/api';
import type { Shelf, ShelfItem } from '../../shared/types';
import './log-form';
import styles from './shelf-board.scss?inline';

const RAIL_SHELF = 'reading';

@customElement('sg-tracker')
export class ShelfBoard extends LitElement {
  static override styles = unsafeCSS(styles);

  @property({ type: Boolean, reflect: true }) rail = false;

  @state() private shelves: Shelf[] = [];

  @state() private items: ShelfItem[] = [];

  @state() private detail: ShelfItem | null = null;

  @state() private error = '';

  @state() private detailError = '';

  override connectedCallback(): void {
    super.connectedCallback();
    void this.reload();
    window.addEventListener('book-added', this.onBookAdded as EventListener);
  }

  override disconnectedCallback(): void {
    window.removeEventListener('book-added', this.onBookAdded as EventListener);
    super.disconnectedCallback();
  }

  private onBookAdded = (): void => {
    void this.reload();
  };

  private async reload(): Promise<void> {
    try {
      const [shelves, items] = await Promise.all([api.shelves(), api.items()]);
      this.shelves = shelves;
      this.items = items;
      this.error = '';
      if (this.detail) {
        this.detail = await api.item(this.detail.id);
      }
    } catch (error) {
      this.error = error instanceof ApiError ? error.message : 'Could not load shelves';
    }
  }

  private async selectItem(itemId: number): Promise<void> {
    this.detailError = '';
    try {
      this.detail = await api.item(itemId);
    } catch (error) {
      this.detailError = error instanceof ApiError ? error.message : 'Could not open that book';
    }
  }

  private closeDetail(): void {
    this.detail = null;
  }

  private async onLogSubmitted(
    event: CustomEvent<{ shelfItemId: number; logDate: string; pagesRead: number; note: string }>,
  ): Promise<void> {
    const { shelfItemId, logDate, pagesRead, note } = event.detail;
    try {
      const log = await api.addLog(shelfItemId, logDate, pagesRead, note);
      const title = this.detail?.book.title ?? 'book';
      window.dispatchEvent(
        new CustomEvent('log-created', { detail: { log, title, pages: pagesRead } }),
      );
      this.detailError = '';
      await this.reload();
    } catch (error) {
      this.detailError = error instanceof ApiError ? error.message : 'Could not save that log';
    }
  }

  private async moveTo(shelfSlug: string): Promise<void> {
    if (!this.detail) {
      return;
    }
    try {
      this.detail = await api.moveItem(this.detail.id, shelfSlug);
      await this.reload();
    } catch (error) {
      this.detailError = error instanceof ApiError ? error.message : 'Could not move this book';
    }
  }

  private async removeItem(): Promise<void> {
    if (!this.detail) {
      return;
    }
    try {
      await api.removeItem(this.detail.id);
      this.detail = null;
      await this.reload();
    } catch (error) {
      this.detailError = error instanceof ApiError ? error.message : 'Could not remove this book';
    }
  }

  private itemsFor(shelfSlug: string): ShelfItem[] {
    return this.items.filter((item) => item.shelf_slug === shelfSlug);
  }

  private progress(item: ShelfItem): number {
    const pages = item.book.page_count;
    if (!pages || pages <= 0) {
      return 0;
    }
    return Math.min(100, Math.round((item.pages_read / pages) * 100));
  }

  override render() {
    if (this.error) {
      return html`<p class="error">${this.error}</p>`;
    }
    return this.rail ? this.renderRail() : this.renderBoard();
  }

  private renderRail() {
    const reading = this.itemsFor(RAIL_SHELF);
    const shelfName = this.shelves.find((shelf) => shelf.slug === RAIL_SHELF)?.name ?? 'Reading';
    return html`
      <div class="rail">
        <div class="rail-head">
          <h3>${shelfName}</h3>
          <span class="count">${reading.length}</span>
        </div>
        ${reading.length === 0
          ? html`<p class="empty">Nothing in progress. Add a book from the catalog.</p>`
          : html`
              <ul class="rail-list">
                ${reading.map(
                  (item) => html`
                    <li>
                      <p class="title">${item.book.title}</p>
                      <p class="author">${item.book.authors}</p>
                      <div class="bar"><span style="width: ${this.progress(item)}%"></span></div>
                      <p class="pages">
                        ${item.pages_read}${item.book.page_count ? ` / ${item.book.page_count}` : ''}
                        pages
                      </p>
                    </li>
                  `,
                )}
              </ul>
            `}
        <p class="rail-foot">Log pages and move books on the Shelves tab.</p>
      </div>
    `;
  }

  private renderBoard() {
    return html`
      <div class="board ${this.detail ? 'with-detail' : ''}">
        <div class="columns">
          ${this.shelves.map((shelf) => {
            const items = this.itemsFor(shelf.slug);
            return html`
              <section class="column">
                <header>
                  <h3>${shelf.name}</h3>
                  <span class="count">${items.length}</span>
                </header>
                ${items.length === 0
                  ? html`<p class="empty">Empty shelf.</p>`
                  : html`
                      <ul class="items">
                        ${items.map(
                          (item) => html`
                            <li>
                              <button
                                class="item ${this.detail?.id === item.id ? 'is-active' : ''}"
                                @click=${() => this.selectItem(item.id)}
                              >
                                <span class="title">${item.book.title}</span>
                                <span class="author">${item.book.authors}</span>
                                <span class="bar"
                                  ><span style="width: ${this.progress(item)}%"></span
                                ></span>
                                <span class="pages">${item.pages_read} pages logged</span>
                              </button>
                            </li>
                          `,
                        )}
                      </ul>
                    `}
              </section>
            `;
          })}
        </div>
        ${this.detail ? this.renderDetail(this.detail) : nothing}
      </div>
    `;
  }

  private renderDetail(item: ShelfItem) {
    return html`
      <aside class="detail">
        <div class="detail-head">
          <span class="eyebrow">Book detail</span>
          <button class="close" @click=${this.closeDetail} aria-label="Close detail">×</button>
        </div>
        <h2>${item.book.title}</h2>
        <p class="authors">${item.book.authors}</p>

        <dl class="facts">
          <div><dt>Pages</dt><dd>${item.book.page_count ?? 'unknown'}</dd></div>
          <div><dt>Logged</dt><dd>${item.pages_read}</dd></div>
          <div><dt>Last entry</dt><dd>${item.last_logged_on ?? 'none'}</dd></div>
        </dl>

        <div class="bar big"><span style="width: ${this.progress(item)}%"></span></div>

        <div class="move">
          <label for="move-shelf">Shelf</label>
          <select id="move-shelf" @change=${this.onMove}>
            ${this.shelves.map(
              (shelf) => html`
                <option value=${shelf.slug} ?selected=${shelf.slug === item.shelf_slug}>
                  ${shelf.name}
                </option>
              `,
            )}
          </select>
          <button class="ghost" @click=${this.removeItem}>Remove</button>
        </div>

        <h3 class="section">Log pages</h3>
        <sg-log-form
          .shelfItemId=${item.id}
          @log-submitted=${this.onLogSubmitted}
        ></sg-log-form>
        ${this.detailError ? html`<p class="error">${this.detailError}</p>` : nothing}

        <h3 class="section">History</h3>
        ${item.logs.length === 0
          ? html`<p class="empty">No entries yet.</p>`
          : html`
              <ul class="history">
                ${item.logs.map(
                  (log) => html`
                    <li>
                      <span class="date">${log.log_date}</span>
                      <span class="pages">${log.pages_read} pages</span>
                      ${log.note ? html`<span class="note">${log.note}</span>` : nothing}
                    </li>
                  `,
                )}
              </ul>
            `}
      </aside>
    `;
  }

  private onMove(event: Event): void {
    void this.moveTo((event.target as HTMLSelectElement).value);
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'sg-tracker': ShelfBoard;
  }
}
