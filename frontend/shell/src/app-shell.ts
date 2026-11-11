import { LitElement, html, unsafeCSS } from 'lit';
import { customElement, state } from 'lit/decorators.js';

import styles from './app-shell.scss?inline';

type ViewName = 'catalog' | 'shelves' | 'insights';

const REMOTES: Record<string, string> = {
  catalog: '/mfe-catalog/mfe-catalog.js',
  tracker: '/mfe-tracker/mfe-tracker.js',
  insights: '/mfe-insights/mfe-insights.js',
};

@customElement('sg-shell')
export class AppShell extends LitElement {
  static override styles = unsafeCSS(styles);

  @state() private view: ViewName = 'catalog';

  @state() private toast = '';

  private toastTimer: number | undefined;

  override connectedCallback(): void {
    super.connectedCallback();
    void this.loadRemotes();
    window.addEventListener('book-added', this.onBookAdded as EventListener);
    window.addEventListener('log-created', this.onLogCreated as EventListener);
  }

  override disconnectedCallback(): void {
    window.removeEventListener('book-added', this.onBookAdded as EventListener);
    window.removeEventListener('log-created', this.onLogCreated as EventListener);
    window.clearTimeout(this.toastTimer);
    super.disconnectedCallback();
  }

  private async loadRemotes(): Promise<void> {
    await Promise.all(
      Object.values(REMOTES).map((url) =>
        import(/* @vite-ignore */ url).catch((error: unknown) => {
          console.error(`failed to load ${url}`, error);
        }),
      ),
    );
  }

  private onBookAdded = (event: CustomEvent<{ shelfName: string; title: string }>): void => {
    this.showToast(`Added "${event.detail.title}" to ${event.detail.shelfName}`);
  };

  private onLogCreated = (event: CustomEvent<{ pages: number; title: string }>): void => {
    this.showToast(`Logged ${event.detail.pages} pages of "${event.detail.title}"`);
  };

  private showToast(message: string): void {
    this.toast = message;
    window.clearTimeout(this.toastTimer);
    this.toastTimer = window.setTimeout(() => {
      this.toast = '';
    }, 3200);
  }

  private select(view: ViewName): void {
    this.view = view;
  }

  override render() {
    return html`
      <header>
        <div class="brand">
          <span class="mark">SG</span>
          <span class="name">ShelfGrid</span>
        </div>
        <nav aria-label="Sections">
          ${(['catalog', 'shelves', 'insights'] as ViewName[]).map(
            (name) => html`
              <button
                class="tab ${this.view === name ? 'is-active' : ''}"
                data-view="${name}"
                @click=${() => this.select(name)}
              >
                ${name === 'catalog' ? 'Catalog' : name === 'shelves' ? 'Shelves' : 'Insights'}
              </button>
            `,
          )}
        </nav>
        <span class="hint">open library + local cache</span>
      </header>

      <main>
        <section class="view catalog-view" ?hidden=${this.view !== 'catalog'}>
          <sg-catalog></sg-catalog>
          <aside class="rail">
            <sg-tracker rail></sg-tracker>
          </aside>
        </section>

        <section class="view shelves-view" ?hidden=${this.view !== 'shelves'}>
          <sg-tracker></sg-tracker>
        </section>

        <section class="view insights-view" ?hidden=${this.view !== 'insights'}>
          <sg-insights></sg-insights>
        </section>
      </main>

      <footer>
        <span>Book metadata from Open Library and Gutendex, cached in PostgreSQL.</span>
        <span class="toast" ?hidden=${!this.toast}>${this.toast}</span>
      </footer>
    `;
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'sg-shell': AppShell;
  }
}
