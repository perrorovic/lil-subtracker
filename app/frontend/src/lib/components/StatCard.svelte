<script lang="ts">
  import type { Component } from 'svelte';

  interface Props {
    title: string;
    value: number | string;
    icon?: Component;
    accent?: 'default' | 'success' | 'warning' | 'danger' | 'muted';
    hint?: string;
    active?: boolean;
  }

  let { title, value, icon: Icon, accent = 'default', hint, active = false }: Props = $props();

  const accentClass: Record<NonNullable<Props['accent']>, string> = {
    default: 'text-foreground',
    success: 'text-emerald-600 dark:text-emerald-400',
    warning: 'text-amber-600 dark:text-amber-400',
    danger: 'text-rose-600 dark:text-rose-400',
    muted: 'text-muted-foreground'
  };
</script>

<div
  class="h-full flex flex-col rounded-lg border border-border bg-card p-4 transition-colors hover:bg-muted/40 hover:border-border/80 {active
    ? 'ring-2 ring-ring/40 border-ring/40 bg-muted/30'
    : ''}"
>
  <div class="flex items-center justify-between gap-2">
    <span class="text-[11px] uppercase tracking-wider text-muted-foreground font-medium">{title}</span>
    {#if Icon}
      <Icon class="h-3.5 w-3.5 text-muted-foreground/70" />
    {/if}
  </div>
  <div class="mt-2 text-2xl sm:text-3xl font-semibold tracking-tight tabular-nums leading-none {accentClass[accent]}">{value}</div>
  <p class="text-[11px] text-muted-foreground mt-1.5 leading-none">{hint ?? ' '}</p>
</div>
