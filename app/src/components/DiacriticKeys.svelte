<script lang="ts">
  /**
   * Lettres du cours au-dessus du champ de saisie : quelques signes (roumain : ă â î ș ț),
   * ou un alphabet entier (serbe), alors sur plusieurs lignes, avec espace et effacement.
   */
  import { course } from '../lib/course.svelte';

  let {
    keys,
    alphabet = false,
    onKey,
    onDelete,
  }: { keys: string[]; alphabet?: boolean; onKey: (ch: string) => void; onDelete?: () => void } = $props();
  let upper = $state(false);
  // mousedown empêché : le champ garde le focus et la position du curseur
  const keepFocus = (e: MouseEvent) => e.preventDefault();
</script>

{#snippet shift()}
  <button type="button" class="touche maj" aria-pressed={upper} title="Majuscules" onmousedown={keepFocus} onclick={() => (upper = !upper)}>⇧</button>
{/snippet}

<div class="touches" class:alphabet role="group" aria-label={`${alphabet ? 'Lettres' : 'Lettres spéciales'} (${course.name})`}>
  {#each keys as k (k)}
    {@const ch = upper ? k.toUpperCase() : k}
    <button type="button" class="touche" lang={course.language} onmousedown={keepFocus} onclick={() => onKey(ch)}>{ch}</button>
  {/each}
  {#if !alphabet}{@render shift()}{/if}
</div>
{#if alphabet}
  <div class="touches">
    {@render shift()}
    <button type="button" class="touche espace" onmousedown={keepFocus} onclick={() => onKey(' ')}>espace</button>
    <button type="button" class="touche maj" aria-label="Effacer" title="Effacer" onmousedown={keepFocus} onclick={() => onDelete?.()}>⌫</button>
  </div>
{/if}

<style>
  .touches { display: flex; gap: 6px; margin-bottom: 8px; }
  .touches.alphabet { display: grid; grid-template-columns: repeat(auto-fill, minmax(40px, 1fr)); }
  .touche {
    flex: 1;
    min-height: 48px;
    padding: 0;
    font-size: 1.3rem;
    background: var(--jaune-clair);
    color: var(--texte);
    border: 2px solid var(--jaune);
  }
  .maj { flex: 0.8; font-size: 1.1rem; }
  .espace { flex: 3; font-size: 1rem; }
  .maj[aria-pressed='true'] { background: var(--jaune); color: #2b2100; }
</style>
