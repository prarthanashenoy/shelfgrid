import { fixture, html } from '@open-wc/testing-helpers';
import { describe, expect, it } from 'vitest';

import './bar-chart';
import type { BarChart } from './bar-chart';

async function renderChart(items: { label: string; value: number }[]): Promise<BarChart> {
  const element = await fixture<BarChart>(html`<sg-bar-chart></sg-bar-chart>`);
  element.heading = 'Pages per month';
  element.items = items;
  await element.updateComplete;
  return element;
}

describe('sg-bar-chart', () => {
  it('renders one bar per item with scaled heights', async () => {
    const element = await renderChart([
      { label: 'Sep 26', value: 50 },
      { label: 'Oct 26', value: 100 },
    ]);

    const bars = Array.from(element.shadowRoot?.querySelectorAll('.bars li .bar span') ?? []);
    expect(bars.length).toBe(2);
    expect((bars[0] as HTMLElement).getAttribute('style')).toContain('height: 50%');
    expect((bars[1] as HTMLElement).getAttribute('style')).toContain('height: 100%');
  });

  it('prints the value and label for each bar', async () => {
    const element = await renderChart([{ label: 'Sep 26', value: 1814 }]);
    const text = (element.shadowRoot?.textContent ?? '').replace(/\s+/g, ' ');
    expect(text).toContain('1,814');
    expect(text).toContain('Sep 26');
    expect(text).toContain('Pages per month');
  });

  it('shows an empty state without items', async () => {
    const element = await renderChart([]);
    expect(element.shadowRoot?.textContent).toContain('No data yet');
  });
});
