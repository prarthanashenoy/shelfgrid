import { LitElement, html, unsafeCSS } from 'lit';
import { customElement, state } from 'lit/decorators.js';

import { api } from '../../shared/api';
import type { InsightSummary, MonthlyInsight, SubjectInsight } from '../../shared/types';
import './bar-chart';
import './stat-card';
import styles from './insights-view.scss?inline';

const MONTH_NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

function monthLabel(isoMonth: string): string {
  const [year, month] = isoMonth.split('-');
  const index = Number.parseInt(month ?? '1', 10) - 1;
  return `${MONTH_NAMES[index] ?? isoMonth} ${year?.slice(2) ?? ''}`.trim();
}

@customElement('sg-insights')
export class InsightsView extends LitElement {
  static override styles = unsafeCSS(styles);

  @state() private summary: InsightSummary | null = null;

  @state() private monthly: MonthlyInsight[] = [];

  @state() private subjects: SubjectInsight[] = [];

  @state() private error = '';

  override connectedCallback(): void {
    super.connectedCallback();
    void this.load();
    window.addEventListener('book-added', this.refresh as EventListener);
    window.addEventListener('log-created', this.refresh as EventListener);
  }

  override disconnectedCallback(): void {
    window.removeEventListener('book-added', this.refresh as EventListener);
    window.removeEventListener('log-created', this.refresh as EventListener);
    super.disconnectedCallback();
  }

  private refresh = (): void => {
    void this.load();
  };

  private async load(): Promise<void> {
    try {
      const [summary, monthly, subjects] = await Promise.all([
        api.summary(),
        api.monthly(),
        api.bySubject(),
      ]);
      this.summary = summary;
      this.monthly = monthly;
      this.subjects = subjects;
      this.error = '';
    } catch {
      this.error = 'Could not load reading stats.';
    }
  }

  override render() {
    return html`
      <section class="insights">
        <div class="head">
          <h2>Reading stats</h2>
          <p class="sub">Totals come from every reading log you have entered.</p>
        </div>

        ${this.error ? html`<p class="error">${this.error}</p>` : ''}

        <div class="cards">
          <sg-stat-card
            label="Books finished"
            .value=${this.summary?.total_books_finished ?? 0}
            hint="on the Finished shelf"
          ></sg-stat-card>
          <sg-stat-card
            label="Pages read"
            .value=${this.summary?.total_pages_read ?? 0}
            hint="${this.summary?.log_entries ?? 0} log entries"
          ></sg-stat-card>
          <sg-stat-card
            label="Books tracked"
            .value=${this.summary?.books_tracked ?? 0}
            hint="across all shelves"
          ></sg-stat-card>
          <sg-stat-card
            label="Pages last 7 days"
            .value=${this.summary?.pages_last_7_days ?? 0}
            hint="rolling week"
          ></sg-stat-card>
        </div>

        <div class="charts">
          <sg-bar-chart
            heading="Pages per month"
            unit="pages logged"
            .items=${this.monthly.map((entry) => ({
              label: monthLabel(entry.month),
              value: entry.pages,
            }))}
          ></sg-bar-chart>
          <sg-bar-chart
            heading="Books per subject"
            unit="books on shelves"
            .items=${this.subjects.map((entry) => ({
              label: entry.subject,
              value: entry.books,
            }))}
          ></sg-bar-chart>
        </div>
      </section>
    `;
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'sg-insights': InsightsView;
  }
}
