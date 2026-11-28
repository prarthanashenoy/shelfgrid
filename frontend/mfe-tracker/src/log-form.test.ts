import { fixture, html } from '@open-wc/testing-helpers';
import { describe, expect, it, vi } from 'vitest';

import './log-form';
import type { LogForm } from './log-form';

async function renderForm(): Promise<LogForm> {
  const element = await fixture<LogForm>(html`<sg-log-form></sg-log-form>`);
  element.shelfItemId = 5;
  await element.updateComplete;
  return element;
}

function type(input: HTMLInputElement | null, value: string): void {
  if (!input) {
    throw new Error('input missing');
  }
  input.value = value;
  input.dispatchEvent(new Event('input', { bubbles: true }));
}

describe('sg-log-form', () => {
  it('defaults the date to today', async () => {
    const element = await renderForm();
    const date = element.shadowRoot?.querySelector<HTMLInputElement>('#log-date');
    expect(date?.value).toBe(new Date().toISOString().slice(0, 10));
  });

  it('rejects an empty or zero page count without emitting', async () => {
    const element = await renderForm();
    const listener = vi.fn();
    element.addEventListener('log-submitted', listener);

    type(element.shadowRoot?.querySelector<HTMLInputElement>('#log-pages') ?? null, '0');
    element.shadowRoot?.querySelector('form')?.dispatchEvent(
      new Event('submit', { bubbles: true, cancelable: true }),
    );
    await element.updateComplete;

    expect(listener).not.toHaveBeenCalled();
    expect(element.shadowRoot?.querySelector('.error')?.textContent).toContain('between 1 and 5000');
  });

  it('emits the log payload for a valid entry', async () => {
    const element = await renderForm();
    const listener = vi.fn();
    element.addEventListener('log-submitted', listener);

    type(element.shadowRoot?.querySelector<HTMLInputElement>('#log-pages') ?? null, '40');
    type(element.shadowRoot?.querySelector<HTMLInputElement>('#log-note') ?? null, '  Morning train ');
    element.shadowRoot?.querySelector('form')?.dispatchEvent(
      new Event('submit', { bubbles: true, cancelable: true }),
    );

    expect(listener).toHaveBeenCalledOnce();
    const detail = (listener.mock.calls[0][0] as CustomEvent).detail;
    expect(detail.shelfItemId).toBe(5);
    expect(detail.pagesRead).toBe(40);
    expect(detail.note).toBe('Morning train');
    expect(detail.logDate).toMatch(/^\d{4}-\d{2}-\d{2}$/);
  });

  it('clears the inputs after a successful submit', async () => {
    const element = await renderForm();
    type(element.shadowRoot?.querySelector<HTMLInputElement>('#log-pages') ?? null, '22');
    element.shadowRoot?.querySelector('form')?.dispatchEvent(
      new Event('submit', { bubbles: true, cancelable: true }),
    );
    await element.updateComplete;

    const pages = element.shadowRoot?.querySelector<HTMLInputElement>('#log-pages');
    expect(pages?.value).toBe('');
  });
});
