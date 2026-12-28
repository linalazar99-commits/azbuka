<script lang="ts">
  /** Série de mots d'un texte : trouver le sens, puis (mot déjà su) retrouver le mot. Un mot manqué revient à la fin. */
  import { untrack } from 'svelte';
  import { course } from '../lib/course.svelte';
  import type { ReadingText } from '../lib/content/types';
  import type { Habit } from '../lib/habit';
  import { buildWordRound, splitSentence, type TextProgress, type WordQuestion } from '../lib/reading';
  import { settings } from '../lib/settings.svelte';
  import { canHear, cleanForSpeech, speak } from '../lib/speech.svelte';
  import { transliterate } from '../lib/translit';
  import type { ReadingRecord } from '../lib/storage/types';
  import Speak from './Speak.svelte';
  import Week from './Week.svelte';

  let {
    text,
    progress,
    habit = null,
    onRecord,
    onBack,
    onExit,
  }: {
    text: ReadingText;
    progress: TextProgress;
    habit?: Habit | null;
    onRecord: (r: Pick<ReadingRecord, 'questions' | 'known' | 'missed'>) => Promise<void>;
    onBack: () => void;
    onExit: () => void;
  } = $props();

  let queue = $state<WordQuestion[]>([]);
  let index = $state(0);
  let size = $state(0);
  let choice = $state<string | null>(null);
  let done = $state(false);
  let known = $state<string[]>([]);
  let missed = $state<string[]>([]);

  const q = $derived(queue[index]);

  function start() {
    queue = untrack(() => buildWordRound(text, progress));
    size = queue.length;
    index = 0;
    choice = null;
    done = false;
    known = [];
    missed = [];
    say();
  }

  /** Le mot serbe s'entend tout de suite quand il est affiché ; sinon seulement après la réponse. */
  function say() {
    const item = queue[index];
    if (item?.ask === 'sens' && settings.autoSpeak && canHear(cleanForSpeech(item.word.lemma))) speak(item.word.lemma, undefined, { auto: true });
  }

  start();

  function answer(c: string) {
    if (choice !== null) return;
    choice = c;
    const w = q.word.lemma;
    const first = !known.includes(w) && !missed.includes(w);
    if (c === q.answer) {
      if (first) known = [...known, w];
    } else {
      if (first) missed = [...missed, w];
      queue = [...queue, { ...q, choices: [...q.choices].reverse() }];
    }
    if (q.ask === 'mot' && settings.autoSpeak && canHear(cleanForSpeech(w))) speak(w, undefined, { auto: true });
  }

  function next() {
    if (index + 1 >= queue.length) {
      done = true;
      void onRecord({ known: [...known], missed: [...missed] }); // copies simples : IndexedDB refuse les proxys de Svelte
      return;
    }
    index += 1;
    choice = null;
    say();
  }

  const left = $derived(text.words.filter((w) => !progress.known.has(w.lemma)).length);
</script>

<header class="barre">
  <button type="button" class="discret" onclick={onBack} aria-label="Revenir au texte">✕</button>
  <div class="progression" role="progressbar" aria-valuemin={0} aria-valuemax={queue.length} aria-valuenow={index + (choice ? 1 : 0)}>
    <div style:width="{((index + (choice !== null || done ? 1 : 0)) / Math.max(queue.length, 1)) * 100}%"></div>
  </div>
</header>

{#if done}
  <div class="carte bilan">
    <h2>{known.length} mot{known.length > 1 ? 's' : ''} sur {size} du premier coup</h2>
    {#if missed.length}
      <p>À revoir : <strong lang={course.language}>{missed.join(', ')}</strong>. Ils reviendront en premier.</p>
    {:else}
      <p>Rien à revoir, bravo !</p>
    {/if}
    {#if habit}
      <Week week={habit.week} />
      {#if habit.doneToday}<p><strong>Objectif du jour atteint.</strong> Tu peux t'arrêter là, à demain !</p>{/if}
    {/if}
    <div class="pile">
      <button type="button" class="principal" onclick={onExit}>{habit?.doneToday ? "C'est tout pour aujourd'hui" : "Retour à l'accueil"}</button>
      <button type="button" class="secondaire" onclick={start}>{left > 0 ? `Encore une série (${left} mot${left > 1 ? 's' : ''} à apprendre)` : 'Encore une série'}</button>
      <button type="button" class="secondaire" onclick={onBack}>Relire le texte</button>
    </div>
  </div>
{:else if q}
  {#key index}
    <div class="carte">
      {#if q.ask === 'sens'}
        <p class="consigne">Que veut dire ce mot ?</p>
        <p class="mot"><span lang={course.language}>{q.word.lemma}</span><Speak text={q.word.lemma} /></p>
      {:else}
        <p class="consigne">Quel est le mot serbe ?</p>
        <p class="mot">{q.word.translation}</p>
      {/if}
      <div class="pile">
        {#each q.choices as c (c)}
          <button
            type="button"
            class="choix"
            class:juste={choice !== null && c === q.answer}
            class:faux={choice === c && c !== q.answer}
            disabled={choice !== null}
            lang={q.ask === 'mot' ? course.language : undefined}
            onclick={() => answer(c)}>{c}</button
          >
        {/each}
      </div>
    </div>
    {#if choice !== null}
      <div class="carte retour" class:bien={choice === q.answer} role="status">
        <p><strong>{choice === q.answer ? 'Oui !' : 'Pas encore.'}</strong> <strong lang={course.language}>{q.word.lemma}</strong><Speak text={q.word.lemma} compact /> <span class="muted">{transliterate(q.word.lemma)}</span> = {q.word.translation}</p>
        {#if q.context}
          <p lang={course.language}>{#each splitSentence(q.context.target, [q.word]) as part, n (n)}{#if part.word}<strong>{part.text}</strong>{:else}{part.text}{/if}{/each}<Speak text={q.context.target} compact /></p>
          <p class="muted">{q.context.translation}</p>
        {/if}
        <button type="button" class="principal" onclick={next}>Continuer</button>
      </div>
    {/if}
  {/key}
{/if}

<style>
  .barre { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; }
  .progression { flex: 1; height: 12px; border-radius: 999px; background: var(--bord); overflow: hidden; }
  .progression div { height: 100%; background: var(--vert); transition: width 0.3s; }
  .consigne { font-weight: 600; margin-top: 0; }
  .mot { font-size: 1.9rem; text-align: center; margin: 12px 0 18px; overflow-wrap: anywhere; line-height: 1.25; }
  .choix { background: var(--bleu-clair); color: var(--texte); border-color: var(--bord); text-align: left; font-size: 1.1rem; }
  .choix:disabled { opacity: 0.55; }
  .choix.juste { background: var(--vert-clair); border-color: var(--vert); opacity: 1; }
  .choix.faux { background: var(--rouge-clair); border-color: var(--rouge); opacity: 1; }
  .retour { border-color: var(--rouge); }
  .retour.bien { border-color: var(--vert); }
  .retour p { margin: 0 0 8px; }
  .bilan { text-align: center; }
</style>
