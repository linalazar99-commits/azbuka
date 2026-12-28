<script lang="ts">
  /** Les 7 derniers jours : un rond plein par jour de pratique. */
  import type { HabitDay } from '../lib/habit';

  let { week }: { week: HabitDay[] } = $props();
  const done = $derived(week.filter((d) => d.done).length);
</script>

<ol class="semaine" aria-label="{done} jour{done > 1 ? 's' : ''} de pratique sur les 7 derniers">
  {#each week as d (d.key)}
    <li class:fait={d.done} class:jour={d.today} aria-hidden="true">
      <span class="rond">{d.done ? '✓' : ''}</span>
      <span class="initiale">{d.label}</span>
    </li>
  {/each}
</ol>

<style>
  .semaine { display: flex; justify-content: space-between; list-style: none; margin: 12px 0; padding: 0; }
  li { display: flex; flex-direction: column; align-items: center; gap: 4px; }
  .rond {
    width: 32px;
    height: 32px;
    border-radius: 999px;
    border: 2px solid var(--bord);
    background: var(--carte);
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
  }
  .fait .rond { background: var(--vert); border-color: var(--vert); color: var(--carte); }
  .jour:not(.fait) .rond { border-color: var(--bleu); border-style: dashed; }
  .initiale { font-size: 0.85rem; color: var(--discret); }
  .jour .initiale { color: var(--texte); font-weight: 700; }
</style>
