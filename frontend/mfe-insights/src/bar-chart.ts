import { LitElement, html, unsafeCSS } from 'lit';
import { customElement, property } from 'lit/decorators.js';

import styles from './bar-chart.scss?inline';

export interface BarDatum {
  label: string;
  value: number;
}

@customElement('sg-bar-chart')
export class BarChart extends LitElement {
  static override styles = unsafeCSS(styles);

  @property({ type: String }) heading = '';

  @property({ type: Array }) items: BarDatum[] = [];

  @property({ type: String }) unit = 'pages';

  override render() {
    const max = Math.max(1, ...this.items.map((item) => item.value));
    return html`
      <div class="chart">
        <h3>${this.heading}</h3>
        ${this.items.length === 0
          ? html`<p class="empty">No data yet.</p>`
          : html`
              <ol class="bars">
                ${this.items.map(
                  (item) => html`
                    <li>
                      <span class="value">${item.value.toLocaleString('en-IN')}</span>
                      <span class="bar"
                        ><span style="height: ${Math.round((item.value / max) * 100)}%"></span
                      ></span>
                      <span class="label">${item.label}</span>
                    </li>
                  `,
                )}
              </ol>
              <p class="unit">${this.unit}</p>
            `}
      </div>
    `;
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'sg-bar-chart': BarChart;
  }
}
