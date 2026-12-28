<script lang="ts">
  /** Champ de saisie, avec les lettres spéciales du cours si la réponse est dans la langue apprise. */
  import { course } from '../lib/course.svelte';
  import DiacriticKeys from './DiacriticKeys.svelte';

  let {
    value = $bindable(''),
    target = true,
    placeholder = '',
    disabled = false,
    letters = null,
    onEnter,
  }: {
    value?: string;
    target?: boolean;
    placeholder?: string;
    disabled?: boolean;
    /** Leçon d'alphabet : seulement les lettres déjà vues. */
    letters?: ReadonlySet<string> | null;
    onEnter: () => void;
  } = $props();

  /** Le clavier du cours est un alphabet entier : le téléphone n'a sans doute pas ces lettres, on remplace son clavier. */
  const alphabet = $derived((course.keyboard ?? []).length >= 20);
  const keys = $derived((course.keyboard ?? []).filter((k) => !letters || letters.has(k)));

  let input: HTMLInputElement | undefined = $state();

  function insert(ch: string) {
    if (!input) return;
    const start = input.selectionStart ?? value.length;
    replace(start, input.selectionEnd ?? value.length, ch);
  }

  function erase() {
    if (!input) return;
    const start = input.selectionStart ?? value.length;
    const end = input.selectionEnd ?? value.length;
    replace(start === end ? Math.max(0, start - 1) : start, end, '');
  }

  function replace(start: number, end: number, ch: string) {
    value = value.slice(0, start) + ch + value.slice(end);
    const pos = start + ch.length;
    requestAnimationFrame(() => {
      input?.focus();
      input?.setSelectionRange(pos, pos);
    });
  }
</script>

{#if target && !disabled && keys.length}
  <DiacriticKeys {keys} {alphabet} onKey={insert} onDelete={erase} />
{/if}
<input
  bind:this={input}
  bind:value
  type="text"
  {placeholder}
  {disabled}
  inputmode={target && alphabet ? 'none' : undefined}
  lang={target ? course.language : course.source_language}
  autocomplete="off"
  autocapitalize="off"
  spellcheck="false"
  aria-label="Ta réponse"
  onkeydown={(e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      onEnter();
    }
  }}
/>
