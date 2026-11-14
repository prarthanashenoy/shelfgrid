import { LitElement, html, nothing, unsafeCSS } from 'lit';
import { customElement, property } from 'lit/decorators.js';

import type { Book } from '../../shared/types';
import styles from './book-card.scss?inline';

const SPINE_HUES = [158, 24, 205, 340, 45, 265];

function spineHue(title: string): number {
  let hash = 0;
  for (const char of title) {
    hash = (hash * 31 + char.charCodeAt(0)) % 997;
  }
  return SPINE_HUES[hash % SPINE_HUES.length];
}

function initials(title: string): string {
  return title
    .split(/\s+/)
    .filter((word) => /[a-z0-9]/i.test(word))
    .slice(0, 2)
    .map((word) => word[0]?.toUpperCase() ?? '')
    .join('');
}

@customElement('sg-book-card')
export class BookCard extends LitElement {
  static override styles = unsafeCSS(styles);

  @property({ type: Object }) book?: Book;

  @property({ type: Boolean, reflect: true }) selected = false;

  private select(): void {
    this.dispatchEvent(
      new CustomEvent('book-selected', { detail: { book: this.book }, bubbles: true, composed: true }),
    );
  }

  override render() {
    const book = this.book;
    if (!book) {
      return nothing;
    }
    const meta = [
      book.first_publish_year ?? 'n.d.',
      book.page_count ? `${book.page_count} pages` : null,
    ]
      .filter(Boolean)
      .join(' · ');

    return html`
      <article
        class="card"
        tabindex="0"
        @click=${this.select}
        @keydown=${(event: KeyboardEvent) => {
          if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            this.select();
          }
        }}
      >
        <div class="spine" style="--spine-hue: ${spineHue(book.title)}">
          <span>${initials(book.title)}</span>
        </div>
        <div class="body">
          <h3>${book.title}</h3>
          <p class="authors">${book.authors || 'Unknown author'}</p>
          <p class="meta">${meta}</p>
          <ul class="chips">
            ${book.subjects.slice(0, 3).map((subject) => html`<li>${subject}</li>`)}
          </ul>
        </div>
      </article>
    `;
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'sg-book-card': BookCard;
  }
}
