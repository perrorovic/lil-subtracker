export type Currency = 'IDR' | 'USD';
export type Status = 'active' | 'expired' | 'cancelled';
export type StatusFilter = 'all' | Status | 'expiring_soon';
export type SortField = 'renewal_date' | 'cost' | 'name' | 'created_at' | 'updated_at';
export type SortOrder = 'asc' | 'desc';
export type BillingCycle = 'daily' | 'weekly' | 'monthly' | 'quarterly' | 'annually';

export interface Subscription {
  id: number;
  name: string;
  owner: string;
  renewal_date: string;
  cost: number;
  currency: Currency;
  status: Status;
  cancelled_date: string | null;
  last_payment_date: string | null;
  last_payment_amount: number | null;
  billing_cycle: BillingCycle | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface SubscriptionInput {
  name: string;
  owner: string;
  renewal_date: string;
  cost: number;
  currency: Currency;
  billing_cycle: BillingCycle | null;
  last_payment_date: string | null;
  notes: string | null;
}

export interface SubscriptionUpdate extends SubscriptionInput {
  status: 'active' | 'cancelled';
  cancelled_date: string | null;
}

export interface PayAction {
  payment_date: string;
  new_renewal_date: string;
  amount_paid: number;
}

export interface CancelAction {
  cancelled_date: string;
}

export interface ListParams {
  q?: string;
  status?: StatusFilter;
  currency?: Currency;
  billing_cycle?: BillingCycle;
  sort?: SortField;
  order?: SortOrder;
}

export interface DashboardCounts {
  total: number;
  active: number;
  expiring_soon: number;
  expired: number;
  cancelled: number;
  monthly_estimate_idr: number;
  usd_to_idr: number;
  fx_fetched_at: string | null;
}
