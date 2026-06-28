<script lang="ts">
  import * as Dialog from '$lib/components/ui/dialog';
  import { Button } from '$lib/components/ui/button';
  import { api } from '$lib/api';
  import { toast } from 'svelte-sonner';
  import type { Subscription } from '$lib/types';

  interface Props {
    open: boolean;
    sub: Subscription | null;
    onDeleted: () => void;
    onOpenChange: (v: boolean) => void;
  }

  let { open = $bindable(), sub, onDeleted, onOpenChange }: Props = $props();
  let working = $state(false);

  async function confirm() {
    if (!sub) return;
    working = true;
    try {
      await api.remove(sub.id);
      toast.success('Subscription deleted');
      onDeleted();
      onOpenChange(false);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Failed to delete');
    } finally {
      working = false;
    }
  }
</script>

<Dialog.Root bind:open onOpenChange={onOpenChange}>
  <Dialog.Content class="sm:max-w-md" onOpenAutoFocus={(e) => e.preventDefault()}>
    <Dialog.Header>
      <Dialog.Title>Delete subscription?</Dialog.Title>
      <Dialog.Description>
        This permanently deletes <span class="font-medium">{sub?.name}</span>. This cannot be undone.
      </Dialog.Description>
    </Dialog.Header>
    <Dialog.Footer>
      <Button variant="ghost" onclick={() => onOpenChange(false)} disabled={working}>Cancel</Button>
      <Button variant="destructive" onclick={confirm} disabled={working}>
        {working ? 'Deleting...' : 'Delete'}
      </Button>
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>
