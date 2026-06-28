<script lang="ts">
  import { onMount } from 'svelte';
  import { page } from '$app/state';
  import { api } from '$lib/api';
  import type {
    DashboardCounts,
    Subscription,
    StatusFilter,
    Currency,
    SortField,
    SortOrder
  } from '$lib/types';
  import StatCard from '$lib/components/StatCard.svelte';
  import StatusBadge from '$lib/components/StatusBadge.svelte';
  import CycleBadge from '$lib/components/CycleBadge.svelte';
  import SubscriptionCard from '$lib/components/SubscriptionCard.svelte';
  import SubscriptionForm from '$lib/components/SubscriptionForm.svelte';
  import DeleteDialog from '$lib/components/DeleteDialog.svelte';
  import PayDialog from '$lib/components/PayDialog.svelte';
  import CancelDialog from '$lib/components/CancelDialog.svelte';
  import { Button } from '$lib/components/ui/button';
  import { Input } from '$lib/components/ui/input';
  import * as Select from '$lib/components/ui/select';
  import * as Table from '$lib/components/ui/table';
  import * as DropdownMenu from '$lib/components/ui/dropdown-menu';
  import * as Tooltip from '$lib/components/ui/tooltip';
  import {
    Plus, Download, Search, MoreHorizontal, Pencil, Trash2,
    CreditCard, Ban, ArrowUpDown,
    Wallet, CheckCircle2, Clock, AlertTriangle, TrendingUp
  } from '@lucide/svelte';
  import { formatDate, formatMoney, toCSV, downloadCSV, isExpiringSoon } from '$lib/format';
  import { toast } from 'svelte-sonner';

  let counts = $state<DashboardCounts | null>(null);
  let subs = $state<Subscription[]>([]);
  let loadingDashboard = $state(true);
  let loadingSubs = $state(true);
  let refreshing = $state(false);
  let initialLoadDone = $state(false);
  let error = $state<string | null>(null);
  let reqSeq = 0;

  let search = $state('');
  let statusFilter = $state<StatusFilter>('all');
  let currencyFilter = $state<'all' | Currency>('all');
  let sortField = $state<SortField>('renewal_date');
  let sortOrder = $state<SortOrder>('asc');

  let formOpen = $state(false);
  let editing = $state<Subscription | null>(null);
  let deleteOpen = $state(false);
  let deleting = $state<Subscription | null>(null);
  let payOpen = $state(false);
  let paying = $state<Subscription | null>(null);
  let cancelOpen = $state(false);
  let cancelling = $state<Subscription | null>(null);

  let searchTimer: ReturnType<typeof setTimeout> | null = null;

  async function loadDashboard() {
    loadingDashboard = true;
    try {
      counts = await api.dashboard();
    } catch (e) {
      error = e instanceof Error ? e.message : 'Failed to load dashboard';
    } finally {
      loadingDashboard = false;
    }
  }

  async function loadSubs() {
    const seq = ++reqSeq;
    if (!initialLoadDone) {
      loadingSubs = true;
    } else {
      refreshing = true;
    }
    error = null;
    try {
      const result = await api.list({
        q: search.trim() || undefined,
        status: statusFilter,
        currency: currencyFilter === 'all' ? undefined : currencyFilter,
        sort: sortField,
        order: sortOrder
      });
      if (seq !== reqSeq) return;
      subs = result;
    } catch (e) {
      if (seq !== reqSeq) return;
      error = e instanceof Error ? e.message : 'Failed to load';
    } finally {
      if (seq === reqSeq) {
        loadingSubs = false;
        refreshing = false;
        initialLoadDone = true;
      }
    }
  }

  async function reload() {
    await Promise.all([loadDashboard(), loadSubs()]);
  }

  onMount(() => {
    const urlStatus = page.url.searchParams.get('status') as StatusFilter | null;
    if (urlStatus) statusFilter = urlStatus;
    reload();
  });

  $effect(() => {
    statusFilter;
    currencyFilter;
    sortField;
    sortOrder;
    loadSubs();
  });

  function onSearchInput() {
    if (searchTimer) clearTimeout(searchTimer);
    searchTimer = setTimeout(loadSubs, 250);
  }

  function setStatus(s: StatusFilter) {
    statusFilter = s;
  }

  function openAdd() {
    editing = null;
    formOpen = true;
  }
  function openEdit(sub: Subscription) {
    editing = sub;
    formOpen = true;
  }
  function openDelete(sub: Subscription) {
    deleting = sub;
    deleteOpen = true;
  }
  function openPay(sub: Subscription) {
    paying = sub;
    payOpen = true;
  }
  function openCancel(sub: Subscription) {
    cancelling = sub;
    cancelOpen = true;
  }

  function exportCsv() {
    if (subs.length === 0) {
      toast.info('Nothing to export');
      return;
    }
    downloadCSV('subscriptions.csv', toCSV(subs));
  }

  function toggleSort(field: SortField) {
    if (sortField === field) {
      sortOrder = sortOrder === 'asc' ? 'desc' : 'asc';
    } else {
      sortField = field;
      sortOrder = 'asc';
    }
  }

  const filterLabels: Record<StatusFilter, string> = {
    all: 'All statuses',
    active: 'Active',
    expiring_soon: 'Expiring soon',
    expired: 'Expired',
    cancelled: 'Cancelled'
  };

  const currencyLabels: Record<'all' | Currency, string> = {
    all: 'All currencies',
    IDR: 'IDR',
    USD: 'USD'
  };

  const sortLabels: Record<SortField, string> = {
    renewal_date: 'Renewal date',
    cost: 'Cost',
    name: 'Name',
    created_at: 'Created',
    updated_at: 'Updated'
  };

  const idrFormatter = new Intl.NumberFormat('id-ID', {
    style: 'currency',
    currency: 'IDR',
    maximumFractionDigits: 0
  });
  const monthlyDisplay = $derived(
    counts ? idrFormatter.format(Math.round(counts.monthly_estimate_idr)) : '...'
  );
</script>

<div class="space-y-6">
  <div class="flex items-end justify-between gap-4 flex-wrap">
    <div>
      <h1 class="text-xl sm:text-2xl font-semibold tracking-tight">Subscriptions</h1>
      <p class="text-xs sm:text-sm text-muted-foreground mt-0.5">
        Track every recurring service in one place.
      </p>
    </div>
    <div class="flex items-center gap-2">
      <Button variant="outline" size="sm" onclick={exportCsv}>
        <Download class="h-4 w-4 sm:mr-1" />
        <span class="hidden sm:inline">Export CSV</span>
      </Button>
      <Button size="sm" onclick={openAdd}>
        <Plus class="h-4 w-4 sm:mr-1" />
        <span class="hidden sm:inline">Add</span>
      </Button>
    </div>
  </div>

  <div class="grid gap-3 sm:gap-4 grid-cols-2 md:grid-cols-3 lg:grid-cols-5">
    <Tooltip.Provider delayDuration={150}>
      <Tooltip.Root>
        <Tooltip.Trigger class="text-left h-full" onclick={() => setStatus('all')}>
          <StatCard
            title="This month*"
            value={loadingDashboard ? '...' : monthlyDisplay}
            icon={TrendingUp}
            hint="Estimate expense"
          />
        </Tooltip.Trigger>
        <Tooltip.Content side="bottom" class="max-w-[260px]">
          <p class="text-xs leading-snug">
            Estimated monthly spend in IDR if all active subs are maintained.
            Normalized by billing cycle. USD converted at 1 USD = {counts ? counts.usd_to_idr.toLocaleString() : '...'} IDR.
          </p>
        </Tooltip.Content>
      </Tooltip.Root>
    </Tooltip.Provider>
    <button class="text-left h-full" onclick={() => setStatus('all')}>
      <StatCard
        title="Total"
        value={loadingDashboard ? '...' : counts?.total ?? 0}
        icon={Wallet}
      />
    </button>
    <button class="text-left h-full" onclick={() => setStatus('expiring_soon')}>
      <StatCard
        title="Expiring"
        value={loadingDashboard ? '...' : counts?.expiring_soon ?? 0}
        icon={Clock}
        accent="warning"
        hint="Next 7 days"
        active={statusFilter === 'expiring_soon'}
      />
    </button>
    <button class="text-left h-full" onclick={() => setStatus('expired')}>
      <StatCard
        title="Expired"
        value={loadingDashboard ? '...' : counts?.expired ?? 0}
        icon={AlertTriangle}
        accent="danger"
        active={statusFilter === 'expired'}
      />
    </button>
    <button class="text-left h-full" onclick={() => setStatus('cancelled')}>
      <StatCard
        title="Cancelled"
        value={loadingDashboard ? '...' : counts?.cancelled ?? 0}
        icon={Ban}
        accent="muted"
        active={statusFilter === 'cancelled'}
      />
    </button>
  </div>

  <div class="flex items-center gap-2 flex-wrap">
    <div class="relative flex-1 min-w-[180px] sm:max-w-sm">
      <Search class="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground transition-opacity {refreshing ? 'opacity-40' : 'opacity-100'}" />
      <Input
        bind:value={search}
        oninput={onSearchInput}
        placeholder="Search..."
        class="pl-8"
      />
    </div>
    <Select.Root type="single" bind:value={currencyFilter as string}>
      <Select.Trigger class="w-[140px]">{currencyLabels[currencyFilter]}</Select.Trigger>
      <Select.Content>
        <Select.Item value="all">All currencies</Select.Item>
        <Select.Item value="IDR">IDR</Select.Item>
        <Select.Item value="USD">USD</Select.Item>
      </Select.Content>
    </Select.Root>
    <Select.Root type="single" bind:value={sortField as string}>
      <Select.Trigger class="w-[160px]">Sort: {sortLabels[sortField]}</Select.Trigger>
      <Select.Content>
        <Select.Item value="renewal_date">Renewal date</Select.Item>
        <Select.Item value="cost">Cost</Select.Item>
        <Select.Item value="name">Name</Select.Item>
        <Select.Item value="created_at">Created</Select.Item>
        <Select.Item value="updated_at">Updated</Select.Item>
      </Select.Content>
    </Select.Root>
    <Button
      variant="outline"
      size="icon"
      onclick={() => (sortOrder = sortOrder === 'asc' ? 'desc' : 'asc')}
      aria-label="Toggle sort direction"
      title={sortOrder === 'asc' ? 'Ascending' : 'Descending'}
    >
      <ArrowUpDown class="h-4 w-4 {sortOrder === 'desc' ? 'rotate-180' : ''} transition-transform" />
    </Button>
  </div>

  {#if error}
    <div class="text-sm text-rose-600 dark:text-rose-400 border border-rose-200 dark:border-rose-500/30 bg-rose-50 dark:bg-rose-500/10 rounded-md px-4 py-3">
      {error}
    </div>
  {/if}

  <!-- Desktop table -->
  <div class="hidden md:block border border-border rounded-lg overflow-hidden relative">
    {#if refreshing}
      <div class="absolute top-0 left-0 right-0 h-0.5 overflow-hidden z-10">
        <div class="h-full w-1/3 bg-primary/60 animate-[indeterminate_1.2s_ease-in-out_infinite]"></div>
      </div>
    {/if}
    <Table.Root>
      <Table.Header>
        <Table.Row>
          <Table.Head>
            <button class="inline-flex items-center gap-1 hover:text-foreground" onclick={() => toggleSort('name')}>Subscriptions</button>
          </Table.Head>
          <Table.Head>Owner</Table.Head>
          <Table.Head>
            <button class="inline-flex items-center gap-1 hover:text-foreground" onclick={() => toggleSort('renewal_date')}>Renewal</button>
          </Table.Head>
          <Table.Head class="text-right">
            <button class="inline-flex items-center gap-1 hover:text-foreground" onclick={() => toggleSort('cost')}>Cost</button>
          </Table.Head>
          <Table.Head>Last paid</Table.Head>
          <Table.Head>Status</Table.Head>
          <Table.Head class="w-[280px] text-center">Actions</Table.Head>
        </Table.Row>
      </Table.Header>
      <Table.Body>
        {#if loadingSubs}
          <Table.Row>
            <Table.Cell colspan={7} class="text-center text-muted-foreground py-8">Loading...</Table.Cell>
          </Table.Row>
        {:else if subs.length === 0}
          <Table.Row>
            <Table.Cell colspan={7} class="text-center text-muted-foreground py-8">
              {search || statusFilter !== 'all' || currencyFilter !== 'all'
                ? 'No matches for the current filters.'
                : 'No subscriptions yet. Add one to get started.'}
            </Table.Cell>
          </Table.Row>
        {:else}
          {#each subs as sub (sub.id)}
            <Table.Row class={sub.status === 'cancelled' ? 'bg-zinc-100/60 dark:bg-zinc-500/5 text-muted-foreground' : sub.status === 'expired' ? 'bg-rose-50/60 dark:bg-rose-500/5' : isExpiringSoon(sub) ? 'bg-amber-50/50 dark:bg-amber-500/5' : ''}>
              <Table.Cell class="font-medium">
                <div class="flex items-center gap-2 flex-wrap">
                  <span>{sub.name}</span>
                  <CycleBadge cycle={sub.billing_cycle} />
                </div>
                {#if sub.notes}
                  <span class="block text-xs text-muted-foreground font-normal truncate max-w-[240px]">{sub.notes}</span>
                {/if}
              </Table.Cell>
              <Table.Cell>{sub.owner}</Table.Cell>
              <Table.Cell>{formatDate(sub.renewal_date)}</Table.Cell>
              <Table.Cell class="text-right tabular-nums">{formatMoney(sub.cost, sub.currency)}</Table.Cell>
              <Table.Cell class="text-muted-foreground">{formatDate(sub.last_payment_date)}</Table.Cell>
              <Table.Cell><StatusBadge {sub} /></Table.Cell>
              <Table.Cell>
                <div class="flex items-center justify-end gap-1">
                  {#if sub.status !== 'cancelled'}
                    <Button variant="ghost" size="sm" onclick={() => openPay(sub)}>
                      <CreditCard class="h-3.5 w-3.5 mr-1" />
                      Pay
                    </Button>
                    <Button variant="ghost" size="sm" onclick={() => openCancel(sub)}>
                      <Ban class="h-3.5 w-3.5 mr-1" />
                      Cancel
                    </Button>
                  {:else}
                    <Button variant="ghost" size="sm" onclick={() => openPay(sub)}>
                      <CreditCard class="h-3.5 w-3.5 mr-1" />
                      Reactivate
                    </Button>
                  {/if}
                  <DropdownMenu.Root>
                    <DropdownMenu.Trigger>
                      {#snippet child({ props })}
                        <Button {...props} variant="ghost" size="icon" class="h-8 w-8">
                          <MoreHorizontal class="h-4 w-4" />
                        </Button>
                      {/snippet}
                    </DropdownMenu.Trigger>
                    <DropdownMenu.Content align="end">
                      <DropdownMenu.Item onclick={() => openEdit(sub)}>
                        <Pencil class="h-4 w-4 mr-2" />
                        Edit
                      </DropdownMenu.Item>
                      <DropdownMenu.Item onclick={() => openDelete(sub)} class="text-rose-600 focus:text-rose-600">
                        <Trash2 class="h-4 w-4 mr-2" />
                        Delete
                      </DropdownMenu.Item>
                    </DropdownMenu.Content>
                  </DropdownMenu.Root>
                </div>
              </Table.Cell>
            </Table.Row>
          {/each}
        {/if}
      </Table.Body>
    </Table.Root>
  </div>

  <!-- Mobile card list -->
  <div class="md:hidden space-y-2 relative">
    {#if refreshing}
      <div class="absolute top-0 left-0 right-0 h-0.5 overflow-hidden z-10 -mt-1">
        <div class="h-full w-1/3 bg-primary/60 animate-[indeterminate_1.2s_ease-in-out_infinite]"></div>
      </div>
    {/if}
    {#if loadingSubs}
      <div class="text-center text-muted-foreground text-sm py-8">Loading...</div>
    {:else if subs.length === 0}
      <div class="text-center text-muted-foreground text-sm py-8 border border-dashed border-border rounded-lg">
        {search || statusFilter !== 'all' || currencyFilter !== 'all'
          ? 'No matches for the current filters.'
          : 'No subscriptions yet. Add one to get started.'}
      </div>
    {:else}
      {#each subs as sub (sub.id)}
        <SubscriptionCard
          {sub}
          onPay={openPay}
          onCancel={openCancel}
          onEdit={openEdit}
          onDelete={openDelete}
        />
      {/each}
    {/if}
  </div>
</div>

<SubscriptionForm
  bind:open={formOpen}
  sub={editing}
  onSaved={reload}
  onOpenChange={(v) => (formOpen = v)}
/>

<DeleteDialog
  bind:open={deleteOpen}
  sub={deleting}
  onDeleted={reload}
  onOpenChange={(v) => (deleteOpen = v)}
/>

<PayDialog
  bind:open={payOpen}
  sub={paying}
  onPaid={reload}
  onOpenChange={(v) => (payOpen = v)}
/>

<CancelDialog
  bind:open={cancelOpen}
  sub={cancelling}
  onCancelled={reload}
  onOpenChange={(v) => (cancelOpen = v)}
/>
