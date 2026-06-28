<script lang="ts">
  import * as Dialog from '$lib/components/ui/dialog';
  import { Button } from '$lib/components/ui/button';
  import { Input } from '$lib/components/ui/input';
  import { Label } from '$lib/components/ui/label';
  import { Separator } from '$lib/components/ui/separator';
  import MoneyInput from '$lib/components/MoneyInput.svelte';
  import { api } from '$lib/api';
  import { toast } from 'svelte-sonner';
  import { todayISO, addCycle } from '$lib/format';
  import type { Subscription } from '$lib/types';

  interface Props {
    open: boolean;
    sub: Subscription | null;
    onPaid: () => void;
    onOpenChange: (v: boolean) => void;
  }

  let { open = $bindable(), sub, onPaid, onOpenChange }: Props = $props();

  let payment_date = $state(todayISO());
  let new_renewal_date = $state('');
  let amount_paid = $state<number>(0);
  let working = $state(false);

  $effect(() => {
    if (open && sub) {
      payment_date = todayISO();
      amount_paid = sub.cost;
      new_renewal_date = sub.billing_cycle ? addCycle(payment_date, sub.billing_cycle) : '';
    }
  });

  $effect(() => {
    if (open && sub && sub.billing_cycle && new_renewal_date.trim() === '' && payment_date) {
      new_renewal_date = addCycle(payment_date, sub.billing_cycle);
    }
  });

  async function confirm() {
    if (!sub) return;
    if (!new_renewal_date) {
      toast.error('Next renewal date is required');
      return;
    }
    working = true;
    try {
      await api.pay(sub.id, { payment_date, new_renewal_date, amount_paid });
      toast.success('Payment recorded');
      onPaid();
      onOpenChange(false);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Failed to record payment');
    } finally {
      working = false;
    }
  }
</script>

{#snippet sectionHeader(label: string)}
  <div class="flex items-center gap-3">
    <span class="text-[10px] uppercase tracking-[0.12em] text-muted-foreground/70 font-medium">{label}</span>
    <Separator class="flex-1" />
  </div>
{/snippet}

<Dialog.Root bind:open onOpenChange={onOpenChange}>
  <Dialog.Content class="sm:max-w-md" onOpenAutoFocus={(e) => e.preventDefault()}>
    <Dialog.Header>
      <Dialog.Title>Record payment</Dialog.Title>
      <Dialog.Description>
        Mark <span class="font-medium">{sub?.name}</span> as paid and set the next renewal date.
      </Dialog.Description>
    </Dialog.Header>

    <div class="space-y-4 py-2">
      <section class="space-y-3">
        {@render sectionHeader('Payment')}
        <div class="grid gap-3">
          <div class="grid gap-1.5">
            <Label for="payment_date">Payment date</Label>
            <Input id="payment_date" type="date" bind:value={payment_date} />
          </div>
          <div class="grid gap-1.5">
            <Label for="amount">Amount paid</Label>
            {#if sub}
              <MoneyInput id="amount" bind:value={amount_paid} currency={sub.currency} placeholder="0" />
            {/if}
            <p class="text-xs text-muted-foreground">Becomes the new cost going forward.</p>
          </div>
        </div>
      </section>

      <section class="space-y-3">
        {@render sectionHeader('Renewal')}
        <div class="grid gap-1.5">
          <Label for="new_renewal_date">Next renewal date</Label>
          <Input id="new_renewal_date" type="date" bind:value={new_renewal_date} />
        </div>
      </section>
    </div>

    <Dialog.Footer>
      <Button variant="ghost" onclick={() => onOpenChange(false)} disabled={working}>Cancel</Button>
      <Button onclick={confirm} disabled={working}>{working ? 'Saving...' : 'Confirm payment'}</Button>
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>
