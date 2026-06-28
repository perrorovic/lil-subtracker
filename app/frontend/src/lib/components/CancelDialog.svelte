<script lang="ts">
  import * as Dialog from '$lib/components/ui/dialog';
  import { Button } from '$lib/components/ui/button';
  import { Input } from '$lib/components/ui/input';
  import { Label } from '$lib/components/ui/label';
  import { Separator } from '$lib/components/ui/separator';
  import { api } from '$lib/api';
  import { toast } from 'svelte-sonner';
  import { todayISO } from '$lib/format';
  import type { Subscription } from '$lib/types';

  interface Props {
    open: boolean;
    sub: Subscription | null;
    onCancelled: () => void;
    onOpenChange: (v: boolean) => void;
  }

  let { open = $bindable(), sub, onCancelled, onOpenChange }: Props = $props();

  let cancelled_date = $state(todayISO());
  let working = $state(false);

  $effect(() => {
    if (open) cancelled_date = todayISO();
  });

  async function confirm() {
    if (!sub) return;
    working = true;
    try {
      await api.cancel(sub.id, { cancelled_date });
      toast.success('Subscription cancelled');
      onCancelled();
      onOpenChange(false);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Failed to cancel');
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
      <Dialog.Title>Cancel subscription</Dialog.Title>
      <Dialog.Description>
        Mark <span class="font-medium">{sub?.name}</span> as cancelled.
      </Dialog.Description>
    </Dialog.Header>

    <div class="space-y-4 py-2">
      <section class="space-y-3">
        {@render sectionHeader('Cancellation')}
        <div class="grid gap-1.5">
          <Label for="cancelled_date">Cancelled date</Label>
          <Input id="cancelled_date" type="date" bind:value={cancelled_date} />
        </div>
      </section>
    </div>

    <Dialog.Footer>
      <Button variant="ghost" onclick={() => onOpenChange(false)} disabled={working}>Back</Button>
      <Button variant="destructive" onclick={confirm} disabled={working}>
        {working ? 'Cancelling...' : 'Confirm cancel'}
      </Button>
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>
