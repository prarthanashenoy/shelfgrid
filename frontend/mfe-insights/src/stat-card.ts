import { LitElement, html, unsafeCSS } from 'lit';
import { customElement, property } from 'lit/decorators.js';

import styles from './stat-card.scss?inline';

@customElement('sg-stat-card')
export class StatCard extends LitElement {
  static override styles = unsafeCSS(styles);

  @property({ type: String }) label = '';

  @property({ type: Number }) value = 0;

  @property({ type: String }) hint = '';

  override render() {
    return html`
      <div class="card">
        <span class="label">${this.label}</span>
        <span class="value">${this.value.toLocaleString('en-IN')}</span>
        ${this.hint ? html`<span class="hint">${this.hint}</span>` : ''}
      </div>
    `;
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'sg-stat-card': StatCard;
  }
}
