<script lang="ts">
  import { Badge } from '$lib/components/ui/badge';
  import type { BillingCycle } from '$lib/types';

  interface Props {
    cycle: BillingCycle | null;
  }

  let { cycle }: Props = $props();

  const labels: Record<BillingCycle, string> = {
    daily: 'Daily',
    weekly: 'Weekly',
    monthly: 'Monthly',
    quarterly: 'Quarterly',
    annually: 'Annually'
  };
</script>

{#if cycle}
  <Badge
    variant="outline"
    class="text-[10px] px-1.5 py-0 font-normal text-muted-foreground border-border/60"
  >
    {labels[cycle]}
  </Badge>
{/if}
