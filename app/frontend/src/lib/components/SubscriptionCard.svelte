<script lang="ts">
  import type { Subscription } from '$lib/types';
  import { Button } from '$lib/components/ui/button';
  import * as DropdownMenu from '$lib/components/ui/dropdown-menu';
  import StatusBadge from '$lib/components/StatusBadge.svelte';
  import CycleBadge from '$lib/components/CycleBadge.svelte';
  import { formatDate, formatMoney, isExpiringSoon } from '$lib/format';
  import { CreditCard, Ban, MoreHorizontal, Pencil, Trash2 } from '@lucide/svelte';

  interface Props {
    sub: Subscription;
    onPay: (s: Subscription) => void;
    onCancel: (s: Subscription) => void;
    onEdit: (s: Subscription) => void;
    onDelete: (s: Subscription) => void;
  }

  let { sub, onPay, onCancel, onEdit, onDelete }: Props = $props();
  const expiring = $derived(isExpiringSoon(sub));
  const cancelled = $derived(sub.status === 'cancelled');
  const expired = $derived(sub.status === 'expired');
</script>

<div
  class="rounded-lg border border-border bg-card p-3 space-y-2 {cancelled
    ? 'bg-zinc-100/60 dark:bg-zinc-500/5 text-muted-foreground'
    : expired
      ? 'bg-rose-50/60 dark:bg-rose-500/5'
      : expiring
        ? 'bg-amber-50/50 dark:bg-amber-500/5'
        : ''}"
>
  <div class="flex items-start justify-between gap-2">
    <div class="min-w-0 flex-1">
      <div class="flex items-center gap-2 flex-wrap">
        <span class="font-medium truncate">{sub.name}</span>
        <CycleBadge cycle={sub.billing_cycle} />
      </div>
      {#if sub.notes}
        <p class="text-xs text-muted-foreground mt-0.5 truncate">{sub.notes}</p>
      {/if}
    </div>
    <StatusBadge {sub} />
  </div>

  <dl class="grid grid-cols-2 gap-x-3 gap-y-1 text-xs">
    <div>
      <dt class="text-muted-foreground">Owner</dt>
      <dd>{sub.owner}</dd>
    </div>
    <div>
      <dt class="text-muted-foreground">Cost</dt>
      <dd class="tabular-nums">{formatMoney(sub.cost, sub.currency)}</dd>
    </div>
    <div>
      <dt class="text-muted-foreground">Renewal</dt>
      <dd>{formatDate(sub.renewal_date)}</dd>
    </div>
    <div>
      <dt class="text-muted-foreground">Last paid</dt>
      <dd>{formatDate(sub.last_payment_date)}</dd>
    </div>
  </dl>

  <div class="flex items-center gap-2 pt-1">
    <Button
      class="flex-1 bg-emerald-600 hover:bg-emerald-500 text-white dark:bg-emerald-500/90 dark:hover:bg-emerald-500 dark:text-white"
      size="sm"
      onclick={() => onPay(sub)}
    >
      <CreditCard class="h-3.5 w-3.5 mr-1" />
      {sub.status === 'cancelled' ? 'Reactivate' : 'Pay'}
    </Button>
    {#if sub.status !== 'cancelled'}
      <Button variant="outline" size="sm" onclick={() => onCancel(sub)}>
        <Ban class="h-3.5 w-3.5 mr-1" />
        Cancel
      </Button>
    {/if}
    <DropdownMenu.Root>
      <DropdownMenu.Trigger>
        {#snippet child({ props })}
          <Button {...props} variant="ghost" size="icon" class="h-8 w-8">
            <MoreHorizontal class="h-4 w-4" />
          </Button>
        {/snippet}
      </DropdownMenu.Trigger>
      <DropdownMenu.Content align="end">
        <DropdownMenu.Item onclick={() => onEdit(sub)}>
          <Pencil class="h-4 w-4 mr-2" />
          Edit
        </DropdownMenu.Item>
        <DropdownMenu.Item onclick={() => onDelete(sub)} class="text-rose-600 focus:text-rose-600">
          <Trash2 class="h-4 w-4 mr-2" />
          Delete
        </DropdownMenu.Item>
      </DropdownMenu.Content>
    </DropdownMenu.Root>
  </div>
</div>
