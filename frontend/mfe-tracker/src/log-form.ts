import { LitElement, html, nothing, unsafeCSS } from 'lit';
import { customElement, property, state } from 'lit/decorators.js';

import { todayIso } from '../../shared/api';
import styles from './log-form.scss?inline';

@customElement('sg-log-form')
export class LogForm extends LitElement {
  static override styles = unsafeCSS(styles);

  @property({ type: Number }) shelfItemId = 0;

  @state() private pages = '';

  @state() private note = '';

  @state() private logDate = todayIso();

  @state() private error = '';

  @state() private busy = false;

  override render() {
    return html`
      <form @submit=${this.onSubmit}>
        <div class="row">
          <label for="log-date">Date</label>
          <input
            id="log-date"
            type="date"
            .value=${this.logDate}
            max=${todayIso()}
            @change=${(event: Event) => {
              this.logDate = (event.target as HTMLInputElement).value;
            }}
          />
        </div>
        <div class="row">
          <label for="log-pages">Pages read</label>
          <input
            id="log-pages"
            type="number"
            min="1"
            max="5000"
            step="1"
            placeholder="40"
            .value=${this.pages}
            @input=${(event: Event) => {
              this.pages = (event.target as HTMLInputElement).value;
            }}
          />
        </div>
        <div class="row">
          <label for="log-note">Note</label>
          <input
            id="log-note"
            type="text"
            maxlength="500"
            placeholder="Optional"
            .value=${this.note}
            @input=${(event: Event) => {
              this.note = (event.target as HTMLInputElement).value;
            }}
          />
        </div>
        <button type="submit" ?disabled=${this.busy}>Log pages</button>
        ${this.error ? html`<p class="error">${this.error}</p>` : nothing}
      </form>
    `;
  }

  private onSubmit(event: Event): void {
    event.preventDefault();
    const pages = Number.parseInt(this.pages, 10);
    if (!Number.isFinite(pages) || pages < 1 || pages > 5000) {
      this.error = 'Enter a page count between 1 and 5000.';
      return;
    }
    if (!this.logDate) {
      this.error = 'Pick a date.';
      return;
    }
    this.error = '';
    this.busy = true;
    this.dispatchEvent(
      new CustomEvent('log-submitted', {
        detail: {
          shelfItemId: this.shelfItemId,
          logDate: this.logDate,
          pagesRead: pages,
          note: this.note.trim(),
        },
        bubbles: true,
        composed: true,
      }),
    );
    this.pages = '';
    this.note = '';
    this.busy = false;
    // Lit skips the property write when the committed value is unchanged, so a
    // quick type-then-submit can leave the typed text visible. Clear it directly.
    this.renderRoot.querySelector<HTMLInputElement>('#log-pages')?.setAttribute('value', '');
    this.renderRoot.querySelectorAll<HTMLInputElement>('input[type="number"], input[type="text"]').forEach(
      (input) => {
        input.value = '';
      },
    );
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'sg-log-form': LogForm;
  }
}
