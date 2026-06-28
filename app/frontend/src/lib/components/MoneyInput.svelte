<script lang="ts">
  import type { Currency } from '$lib/types';

  interface Props {
    value: number;
    currency: Currency;
    id?: string;
    placeholder?: string;
  }

  let { value = $bindable(0), currency, id, placeholder = '0' }: Props = $props();

  const config = $derived(
    currency === 'IDR'
      ? { symbol: 'Rp', decimals: 0, thousand: '.', decimal: ',' }
      : { symbol: '$', decimals: 2, thousand: ',', decimal: '.' }
  );

  let raw = $state('');
  let focused = $state(false);
  let lastSyncedValue = $state<number | null>(null);
  let lastSyncedCurrency = $state<Currency | null>(null);

  function formatDisplay(n: number): string {
    if (!isFinite(n) || n === 0) return '';
    const fixed = n.toFixed(config.decimals);
    const [intPart, decPart] = fixed.split('.');
    const withThousands = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, config.thousand);
    return decPart ? `${withThousands}${config.decimal}${decPart}` : withThousands;
  }

  function parseRaw(s: string): number {
    if (!s) return 0;
    let cleaned = s.replace(new RegExp(`\\${config.thousand}`, 'g'), '');
    cleaned = cleaned.replace(config.decimal, '.');
    cleaned = cleaned.replace(/[^\d.]/g, '');
    const firstDot = cleaned.indexOf('.');
    if (firstDot !== -1) {
      cleaned = cleaned.slice(0, firstDot + 1) + cleaned.slice(firstDot + 1).replace(/\./g, '');
    }
    if (config.decimals === 0) cleaned = cleaned.split('.')[0];
    const n = Number(cleaned);
    return isFinite(n) ? n : 0;
  }

  $effect(() => {
    if (value !== lastSyncedValue || currency !== lastSyncedCurrency) {
      lastSyncedValue = value;
      lastSyncedCurrency = currency;
      if (!focused) raw = formatDisplay(value);
    }
  });

  function countDigits(s: string, end: number): number {
    let n = 0;
    for (let i = 0; i < end && i < s.length; i++) {
      if (/\d/.test(s[i])) n++;
    }
    return n;
  }

  function offsetForDigit(s: string, digitsBefore: number): number {
    if (digitsBefore <= 0) return 0;
    let seen = 0;
    for (let i = 0; i < s.length; i++) {
      if (/\d/.test(s[i])) {
        seen++;
        if (seen === digitsBefore) return i + 1;
      }
    }
    return s.length;
  }

  function onInput(e: Event) {
    const target = e.target as HTMLInputElement;
    const input = target.value;
    const selStart = target.selectionStart ?? input.length;
    const digitsBefore = countDigits(input, selStart);

    const parsed = parseRaw(input);
    value = parsed;
    lastSyncedValue = parsed;
    raw = formatDisplay(parsed);

    requestAnimationFrame(() => {
      target.value = raw;
      const pos = offsetForDigit(raw, digitsBefore);
      target.setSelectionRange(pos, pos);
    });
  }

  function onFocus() {
    focused = true;
  }

  function onBlur() {
    focused = false;
    raw = formatDisplay(value);
  }
</script>

<div class="relative">
  <span
    class="absolute left-3 top-1/2 -translate-y-1/2 text-sm text-muted-foreground pointer-events-none select-none tabular-nums"
  >
    {config.symbol}
  </span>
  <input
    {id}
    type="text"
    inputmode={config.decimals > 0 ? 'decimal' : 'numeric'}
    {placeholder}
    value={raw}
    oninput={onInput}
    onfocus={onFocus}
    onblur={onBlur}
    class="flex h-9 w-full rounded-md border border-input bg-transparent pl-9 pr-3 py-1 text-base shadow-xs transition-colors placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50 md:text-sm tabular-nums text-right"
    autocomplete="off"
  />
</div>
