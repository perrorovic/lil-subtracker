<script lang="ts">
  import { onMount } from 'svelte';
  import { page } from '$app/state';
  import { goto } from '$app/navigation';

  onMount(() => {
    const qs = page.url.searchParams.toString();
    goto(qs ? `/?${qs}` : '/', { replaceState: true });
  });
</script>
