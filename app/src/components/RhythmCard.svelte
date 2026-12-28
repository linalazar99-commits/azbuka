<script lang="ts">
  /** Accueil : la séance du jour en un geste, la semaine, la série, et les lettres déjà lues. */
  import { course } from '../lib/course.svelte';
  import { LETTER_GOAL, type Rhythm } from '../lib/habit';
  import Week from './Week.svelte';

  let { rhythm, onStart, onOpen }: { rhythm: Rhythm; onStart: () => void; onOpen: (ruleId: string) => void } = $props();

  const h = $derived(rhythm.habit);
  const read = $derived(rhythm.letters.filter((l) => l.learned).length);
  const left = $derived(h.goal - h.todayCount);
  const days = (n: number) => `${n} jour${n > 1 ? 's' : ''}`;
</script>

<section class="carte rythme">
  <h2>{h.doneToday ? "C'est fait pour aujourd'hui" : 'Ta séance du jour'}</h2>
  <Week week={h.week} />
  <p class="serie">
    {#if h.streak > 0}
      <strong>{days(h.streak)} de pratique à la suite.</strong> Un jour manqué ne casse pas la série.
    {:else if h.totalDays > 0}
      <strong>{days(h.totalDays)} de pratique en tout.</strong> On reprend quand tu veux.
    {:else}
      Cinq minutes suffisent pour lire tes premiers mots.
    {/if}
  </p>
  {#if h.doneToday}
    <p>Tu peux poser le téléphone, à demain !</p>
    <button type="button" class="secondaire large" onclick={onStart}>Continuer quand même</button>
  {:else}
    <button type="button" class="principal" onclick={onStart}>
      {#if rhythm.lessonIsNew}Découvrir la leçon{:else if h.todayCount > 0}Finir la séance ({left} exercice{left > 1 ? 's' : ''}){:else}Commencer (5 min){/if}
    </button>
  {/if}
</section>

{#if rhythm.letters.length}
  <section class="carte">
    <h2>Mon alphabet : {read} lettre{read > 1 ? 's' : ''} sur {rhythm.letters.length}</h2>
    <div class="lettres" lang={course.language}>
      {#each rhythm.letters as l (l.letter)}
        <button
          type="button"
          class="lettre"
          class:lue={l.learned}
          class:encours={!l.learned && l.count > 0}
          aria-label="{l.letter} : {l.learned ? 'lue' : `${l.count} sur ${LETTER_GOAL}`}, ouvrir la leçon"
          onclick={() => onOpen(l.ruleId)}>{l.letter}</button
        >
      {/each}
    </div>
    <p class="muted petit">
      Une lettre s'allume après {LETTER_GOAL} bonnes réponses sans aide.
      {#if rhythm.words > 0}Mots lus : <strong>{rhythm.words}</strong>.{/if}
    </p>
  </section>
{/if}

<style>
  .rythme { border-color: var(--bleu); }
  .serie { margin: 0 0 12px; }
  .large { width: 100%; }
  .lettres { display: grid; grid-template-columns: repeat(auto-fill, minmax(44px, 1fr)); gap: 6px; }
  .lettre {
    min-height: 44px;
    padding: 0;
    font-size: 1.25rem;
    background: var(--carte);
    color: var(--discret);
    border: 2px solid var(--bord);
  }
  .lettre.encours { border-color: var(--jaune); background: var(--jaune-clair); color: var(--texte); }
  .lettre.lue { border-color: var(--vert); background: var(--vert); color: var(--carte); }
  .petit { font-size: 0.9rem; margin: 10px 0 0; }
</style>
