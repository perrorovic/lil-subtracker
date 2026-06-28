import type { BillingCycle, Currency, Subscription, Status } from './types';

export const EXPIRING_WINDOW_DAYS = 7;

const formatters: Record<Currency, Intl.NumberFormat> = {
  IDR: new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', maximumFractionDigits: 0 }),
  USD: new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' })
};

export function formatMoney(amount: number, currency: Currency): string {
  return formatters[currency].format(amount);
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return '-';
  const d = new Date(iso + 'T00:00:00');
  if (isNaN(d.getTime())) return iso;
  return d.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: '2-digit' });
}

export function daysUntil(iso: string): number {
  const target = new Date(iso + 'T00:00:00');
  const now = new Date();
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  return Math.round((target.getTime() - today.getTime()) / (1000 * 60 * 60 * 24));
}

export function isExpiringSoon(sub: Subscription): boolean {
  if (sub.status !== 'active') return false;
  const d = daysUntil(sub.renewal_date);
  return d >= 0 && d <= EXPIRING_WINDOW_DAYS;
}

export function effectiveStatus(sub: Subscription): Status | 'expiring_soon' {
  if (isExpiringSoon(sub)) return 'expiring_soon';
  return sub.status;
}

export function addCycle(iso: string, cycle: BillingCycle): string {
  const d = new Date(iso + 'T00:00:00');
  if (isNaN(d.getTime())) return iso;
  switch (cycle) {
    case 'daily':
      d.setDate(d.getDate() + 1);
      break;
    case 'weekly':
      d.setDate(d.getDate() + 7);
      break;
    case 'monthly':
      addMonthsClamped(d, 1);
      break;
    case 'quarterly':
      addMonthsClamped(d, 3);
      break;
    case 'annually':
      addMonthsClamped(d, 12);
      break;
  }
  const yyyy = d.getFullYear();
  const mm = String(d.getMonth() + 1).padStart(2, '0');
  const dd = String(d.getDate()).padStart(2, '0');
  return `${yyyy}-${mm}-${dd}`;
}

function addMonthsClamped(d: Date, months: number): void {
  const targetDay = d.getDate();
  d.setDate(1);
  d.setMonth(d.getMonth() + months);
  const lastDayOfTargetMonth = new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate();
  d.setDate(Math.min(targetDay, lastDayOfTargetMonth));
}

export function todayISO(): string {
  const d = new Date();
  const yyyy = d.getFullYear();
  const mm = String(d.getMonth() + 1).padStart(2, '0');
  const dd = String(d.getDate()).padStart(2, '0');
  return `${yyyy}-${mm}-${dd}`;
}

export function toCSV(subs: Subscription[]): string {
  const headers = [
    'id', 'name', 'owner', 'renewal_date', 'cost',
    'currency', 'status', 'cancelled_date', 'last_payment_date',
    'notes', 'created_at', 'updated_at'
  ];
  const escape = (v: unknown) => {
    if (v === null || v === undefined) return '';
    const s = String(v);
    if (s.includes(',') || s.includes('"') || s.includes('\n')) {
      return `"${s.replace(/"/g, '""')}"`;
    }
    return s;
  };
  const rows = subs.map(s => headers.map(h => escape((s as any)[h])).join(','));
  return [headers.join(','), ...rows].join('\n');
}

export function downloadCSV(filename: string, content: string) {
  const blob = new Blob([content], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
