<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { Input } from '$lib/components/ui/input';
  import { Label } from '$lib/components/ui/label';
  import * as Select from '$lib/components/ui/select';
  import * as Dialog from '$lib/components/ui/dialog';
  import { Separator } from '$lib/components/ui/separator';
  import MoneyInput from '$lib/components/MoneyInput.svelte';
  import { api } from '$lib/api';
  import type { Subscription, Currency, BillingCycle, SubscriptionInput, SubscriptionUpdate } from '$lib/types';
  import { toast } from 'svelte-sonner';
  import { todayISO, addCycle } from '$lib/format';

  interface Props {
    open: boolean;
    sub: Subscription | null;
    onSaved: () => void;
    onOpenChange: (v: boolean) => void;
  }

  let { open = $bindable(), sub, onSaved, onOpenChange }: Props = $props();

  let name = $state('');
  let owner = $state('');
  let renewal_date = $state('');
  let cost = $state<number>(0);
  let currency = $state<Currency>('IDR');
  let billing_cycle = $state<BillingCycle | 'none'>('none');
  let last_payment_date = $state('');
  let notes = $state('');
  let status = $state<'active' | 'cancelled'>('active');
  let cancelled_date = $state('');
  let saving = $state(false);

  $effect(() => {
    if (billing_cycle !== 'none' && renewal_date.trim() === '') {
      const base = last_payment_date.trim() || todayISO();
      renewal_date = addCycle(base, billing_cycle);
    }
  });

  $effect(() => {
    if (open) {
      if (sub) {
        name = sub.name;
        owner = sub.owner;
        renewal_date = sub.renewal_date;
        cost = sub.cost;
        currency = sub.currency;
        billing_cycle = sub.billing_cycle ?? 'none';
        last_payment_date = sub.last_payment_date ?? '';
        notes = sub.notes ?? '';
        status = sub.status === 'cancelled' ? 'cancelled' : 'active';
        cancelled_date = sub.cancelled_date ?? todayISO();
      } else {
        name = '';
        owner = '';
        renewal_date = '';
        cost = 0;
        currency = 'IDR';
        billing_cycle = 'none';
        last_payment_date = '';
        notes = '';
        status = 'active';
        cancelled_date = todayISO();
      }
    }
  });

  async function save() {
    saving = true;
    try {
      const cycle: BillingCycle | null = billing_cycle === 'none' ? null : billing_cycle;
      const base: SubscriptionInput = {
        name: name.trim(),
        owner: owner.trim(),
        renewal_date,
        cost: Number(cost),
        currency,
        billing_cycle: cycle,
        last_payment_date: last_payment_date.trim() === '' ? null : last_payment_date,
        notes: notes.trim() === '' ? null : notes.trim()
      };
      if (sub) {
        const payload: SubscriptionUpdate = {
          ...base,
          status,
          cancelled_date: status === 'cancelled' ? cancelled_date : null
        };
        await api.update(sub.id, payload);
        toast.success('Subscription updated');
      } else {
        await api.create(base);
        toast.success('Subscription created');
      }
      onSaved();
      onOpenChange(false);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Failed to save');
    } finally {
      saving = false;
    }
  }

  const cycleLabels: Record<BillingCycle | 'none', string> = {
    none: 'No cycle tag',
    daily: 'Daily',
    weekly: 'Weekly',
    monthly: 'Monthly',
    quarterly: 'Quarterly',
    annually: 'Annually'
  };
</script>

{#snippet sectionHeader(label: string)}
  <div class="flex items-center gap-3">
    <span class="text-[10px] uppercase tracking-[0.12em] text-muted-foreground/70 font-medium">{label}</span>
    <Separator class="flex-1" />
  </div>
{/snippet}

<Dialog.Root bind:open onOpenChange={onOpenChange}>
  <Dialog.Content class="sm:max-w-lg" onOpenAutoFocus={(e) => e.preventDefault()}>
    <Dialog.Header>
      <Dialog.Title>{sub ? 'Edit subscription' : 'Add subscription'}</Dialog.Title>
      <Dialog.Description>
        {sub ? 'Update the details below.' : 'Track a new recurring subscription.'}
      </Dialog.Description>
    </Dialog.Header>

    <div class="space-y-4 py-2">
      <section class="space-y-3">
        {@render sectionHeader('Basics')}
        <div class="grid gap-3">
          <div class="grid gap-1.5">
            <Label for="name">Name</Label>
            <Input id="name" bind:value={name} placeholder="Subscription name" />
          </div>
          <div class="grid gap-1.5">
            <Label for="owner">Owner</Label>
            <Input id="owner" bind:value={owner} placeholder="Team or person responsible" />
          </div>
        </div>
      </section>

      <section class="space-y-3">
        {@render sectionHeader('Cost')}
        <div class="grid gap-3 sm:grid-cols-[110px_1fr]">
          <div class="grid gap-1.5">
            <Label>Currency</Label>
            <Select.Root type="single" bind:value={currency as string}>
              <Select.Trigger>{currency}</Select.Trigger>
              <Select.Content>
                <Select.Item value="IDR">IDR</Select.Item>
                <Select.Item value="USD">USD</Select.Item>
              </Select.Content>
            </Select.Root>
          </div>
          <div class="grid gap-1.5">
            <Label for="cost">Cost</Label>
            <MoneyInput id="cost" bind:value={cost} {currency} placeholder="0" />
          </div>
        </div>
      </section>

      <section class="space-y-3">
        {@render sectionHeader('Schedule')}
        <div class="grid gap-3 sm:grid-cols-2">
          <div class="grid gap-1.5">
            <Label for="renewal">Renewal date</Label>
            <Input id="renewal" type="date" bind:value={renewal_date} />
          </div>
          <div class="grid gap-1.5">
            <Label>Billing cycle (optional)</Label>
            <Select.Root type="single" bind:value={billing_cycle as string}>
              <Select.Trigger>{cycleLabels[billing_cycle]}</Select.Trigger>
              <Select.Content>
                <Select.Item value="none">No cycle tag</Select.Item>
                <Select.Item value="daily">Daily</Select.Item>
                <Select.Item value="weekly">Weekly</Select.Item>
                <Select.Item value="monthly">Monthly</Select.Item>
                <Select.Item value="quarterly">Quarterly</Select.Item>
                <Select.Item value="annually">Annually</Select.Item>
              </Select.Content>
            </Select.Root>
          </div>
        </div>
        <div class="grid gap-3 sm:grid-cols-2">
          <div class="grid gap-1.5">
            <Label for="last-paid">Last payment date (optional)</Label>
            <Input id="last-paid" type="date" bind:value={last_payment_date} />
          </div>
          {#if sub}
            <div class="grid gap-1.5">
              <Label>Status</Label>
              <Select.Root type="single" bind:value={status as string}>
                <Select.Trigger>{status === 'active' ? 'Active' : 'Cancelled'}</Select.Trigger>
                <Select.Content>
                  <Select.Item value="active">Active</Select.Item>
                  <Select.Item value="cancelled">Cancelled</Select.Item>
                </Select.Content>
              </Select.Root>
            </div>
          {/if}
        </div>
        {#if sub && status === 'cancelled'}
          <div class="grid gap-1.5">
            <Label for="cancelled-date">Cancelled date</Label>
            <Input id="cancelled-date" type="date" bind:value={cancelled_date} />
          </div>
        {/if}
      </section>

      <section class="space-y-3">
        {@render sectionHeader('Notes')}
        <Input id="notes" bind:value={notes} placeholder="e.g. team plan, 5 seats, billed yearly" />
      </section>
    </div>

    <Dialog.Footer>
      <Button variant="ghost" onclick={() => onOpenChange(false)} disabled={saving}>Cancel</Button>
      <Button onclick={save} disabled={saving}>{saving ? 'Saving...' : 'Save'}</Button>
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>
