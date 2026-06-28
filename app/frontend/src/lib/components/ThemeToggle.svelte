<script lang="ts">
  import { toggleMode, userPrefersMode } from 'mode-watcher';
  import { Button } from '$lib/components/ui/button';
  import { Sun, Moon } from '@lucide/svelte';

  const isDark = $derived(userPrefersMode.current === 'dark');
</script>

<Button
  variant="ghost"
  size="icon"
  onclick={toggleMode}
  aria-label="Toggle theme"
  class="relative overflow-hidden"
>
  <span class="absolute inset-0 flex items-center justify-center transition-all duration-300 ease-out {isDark ? 'opacity-0 -rotate-90 scale-50' : 'opacity-100 rotate-0 scale-100'}">
    <Sun class="h-4 w-4" />
  </span>
  <span class="absolute inset-0 flex items-center justify-center transition-all duration-300 ease-out {isDark ? 'opacity-100 rotate-0 scale-100' : 'opacity-0 rotate-90 scale-50'}">
    <Moon class="h-4 w-4" />
  </span>
</Button>
