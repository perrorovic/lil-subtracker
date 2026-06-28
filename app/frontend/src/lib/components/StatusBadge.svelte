<script lang="ts">
  import { Badge } from '$lib/components/ui/badge';
  import type { Subscription } from '$lib/types';
  import { effectiveStatus } from '$lib/format';

  interface Props {
    sub: Subscription;
  }

  let { sub }: Props = $props();

  const status = $derived(effectiveStatus(sub));

  const styles: Record<string, string> = {
    active:
      'bg-emerald-100 text-emerald-700 border-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-500/30',
    expiring_soon:
      'bg-amber-100 text-amber-700 border-amber-200 dark:bg-amber-500/15 dark:text-amber-300 dark:border-amber-500/30',
    expired:
      'bg-rose-100 text-rose-700 border-rose-200 dark:bg-rose-500/15 dark:text-rose-300 dark:border-rose-500/30',
    cancelled:
      'bg-zinc-100 text-zinc-600 border-zinc-200 dark:bg-zinc-500/15 dark:text-zinc-300 dark:border-zinc-500/30'
  };

  const labels: Record<string, string> = {
    active: 'Active',
    expiring_soon: 'Expiring soon',
    expired: 'Expired',
    cancelled: 'Cancelled'
  };
</script>

<Badge variant="outline" class={styles[status]}>{labels[status]}</Badge>
