import type {
  Subscription,
  SubscriptionInput,
  SubscriptionUpdate,
  DashboardCounts,
  ListParams,
  PayAction,
  CancelAction
} from './types';

const BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:3001/api';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? body.error ?? detail;
    } catch {}
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

function buildQuery(params: ListParams = {}): string {
  const search = new URLSearchParams();
  if (params.q) search.set('q', params.q);
  if (params.status && params.status !== 'all') search.set('status', params.status);
  if (params.currency) search.set('currency', params.currency);
  if (params.billing_cycle) search.set('billing_cycle', params.billing_cycle);
  if (params.sort) search.set('sort', params.sort);
  if (params.order) search.set('order', params.order);
  const q = search.toString();
  return q ? `?${q}` : '';
}

export const api = {
  list: (params?: ListParams) =>
    request<Subscription[]>(`/subscriptions${buildQuery(params)}`),
  get: (id: number) => request<Subscription>(`/subscriptions/${id}`),
  create: (data: SubscriptionInput) =>
    request<Subscription>('/subscriptions', {
      method: 'POST',
      body: JSON.stringify(data)
    }),
  update: (id: number, data: SubscriptionUpdate) =>
    request<Subscription>(`/subscriptions/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data)
    }),
  pay: (id: number, data: PayAction) =>
    request<Subscription>(`/subscriptions/${id}/pay`, {
      method: 'POST',
      body: JSON.stringify(data)
    }),
  cancel: (id: number, data: CancelAction) =>
    request<Subscription>(`/subscriptions/${id}/cancel`, {
      method: 'POST',
      body: JSON.stringify(data)
    }),
  remove: (id: number) =>
    request<void>(`/subscriptions/${id}`, { method: 'DELETE' }),
  dashboard: () => request<DashboardCounts>('/dashboard')
};
