<script lang="ts">
  import '../app.css';
  import { ModeWatcher } from 'mode-watcher';
  import { Toaster } from '$lib/components/ui/sonner';
  import ThemeToggle from '$lib/components/ThemeToggle.svelte';
  import { Wallet, TriangleAlert } from '@lucide/svelte';
  import { isDemo, appTitle } from '$lib/demo';

  let { children } = $props();
</script>

<svelte:head>
  <title>{appTitle}</title>
</svelte:head>

<ModeWatcher />
<Toaster richColors position="top-right" />

<div class="min-h-screen bg-background text-foreground">
  {#if isDemo}
    <div class="border-b border-amber-500/30 bg-amber-100/70 dark:bg-amber-500/10 text-amber-900 dark:text-amber-200">
      <div class="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8 py-2 flex items-start sm:items-center gap-2 text-xs sm:text-sm">
        <TriangleAlert class="h-4 w-4 mt-0.5 sm:mt-0 shrink-0" />
        <span>
          This is a demo. Data may be wiped and the site may be terminated at any time.
        </span>
      </div>
    </div>
  {/if}
  <header class="border-b border-border bg-background/95 backdrop-blur sticky top-0 z-10">
    <div class="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8 h-12 sm:h-14 flex items-center justify-between">
      <a href="/" class="flex items-center gap-2 font-semibold tracking-tight">
        <Wallet class="h-5 w-5" />
        <span>{appTitle}</span>
      </a>
      <ThemeToggle />
    </div>
  </header>

  <main class="mx-auto max-w-6xl px-3 sm:px-6 lg:px-8 py-4 sm:py-8">
    {@render children()}
  </main>
</div>
