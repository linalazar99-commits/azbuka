<script lang="ts">
  /** Un texte à lire : phrase par phrase (son, traduction, mots), puis les questions, puis les mots à retenir. */
  import { onDestroy, onMount } from 'svelte';
  import { course } from '../lib/course.svelte';
  import type { ReadingText, Rule } from '../lib/content/types';
  import type { Habit } from '../lib/habit';
  import { splitSentence, type TextProgress } from '../lib/reading';
  import { preloadSound, recordings } from '../lib/recordings.svelte';
  import { cleanForSpeech, speak, speechSupported, stopSpeaking } from '../lib/speech.svelte';
  import { transliterate } from '../lib/translit';
  import type { ReadingRecord } from '../lib/storage/types';
  import Speak from './Speak.svelte';
  import WordRound from './WordRound.svelte';

  let {
    text,
    progress,
    rules,
    habit = null,
    onRecord,
    onOpenRule,
    onExit,
  }: {
    text: ReadingText;
    progress: TextProgress;
    /** Leçons liées, celles qui existent dans le contenu. */
    rules: Rule[];
    habit?: Habit | null;
    onRecord: (r: Pick<ReadingRecord, 'questions' | 'known' | 'missed'>) => Promise<void>;
    onOpenRule: (id: string) => void;
    onExit: () => void;
  } = $props();

  const sentences = $derived(text.paragraphs.flat());
  const starts = $derived(text.paragraphs.map((_, p) => text.paragraphs.slice(0, p).reduce((n, x) => n + x.length, 0)));
  const canSpeak = $derived(speechSupported() || Object.keys(recordings.files).length > 0);

  /** Phrase ouverte (numéro dans tout le texte). */
  let open = $state<number | null>(null);
  /** Lecture suivie de tout le texte. */
  let playing = $state(false);
  let showAll = $state(false);
  let latin = $state(false);
  let words = $state(false);
  // svelte-ignore state_referenced_locally
  let picked = $state<(string | null)[]>(text.questions.map(() => null));
  const right = $derived(picked.filter((a, i) => a === text.questions[i].answer).length);
  const finished = $derived(picked.every((a) => a !== null));

  onMount(() => preloadSound(cleanForSpeech(text.title)));
  onDestroy(() => stopSpeaking());

  function openSentence(i: number) {
    playing = false;
    if (open === i) {
      open = null;
      stopSpeaking();
      return;
    }
    open = i;
    if (canSpeak) speak(sentences[i].target);
  }

  function playFrom(i: number) {
    if (i >= sentences.length) {
      playing = false;
      open = null;
      return;
    }
    playing = true;
    open = i;
    document.getElementById(`phrase-${i}`)?.scrollIntoView({ block: 'center', behavior: 'smooth' });
    const res = speak(sentences[i].target, undefined, { onEnd: () => playing && setTimeout(() => playing && playFrom(i + 1), 450) });
    if (res !== 'ok') playing = false;
  }

  function stop() {
    playing = false;
    stopSpeaking();
  }

  function pick(i: number, choice: string) {
    if (picked[i] !== null) return;
    picked[i] = choice;
    if (picked.every((a) => a !== null)) void onRecord({ questions: { right, total: text.questions.length } });
  }

  function startWords() {
    stop();
    words = true;
    window.scrollTo({ top: 0 });
  }
</script>

{#if words}
  <WordRound {text} {progress} {habit} {onRecord} onBack={() => { words = false; window.scrollTo({ top: 0 }); }} {onExit} />
{:else}
  <article class="texte">
    <p class="ligne">
      <span class="badge">{text.level}</span>
      {#if progress.read}<span class="lu">Lu</span>{/if}
    </p>
    <h1><span lang={course.language}>{text.title}</span><Speak text={text.title} /></h1>
    <p class="muted sous-titre">{text.title_translation}</p>

    <div class="outils">
      {#if canSpeak}
        {#if playing}
          <button type="button" class="outil actif" onclick={stop}>⏹ Arrêter</button>
        {:else}
          <button type="button" class="outil" onclick={() => playFrom(open ?? 0)}>▶ {open === null ? 'Écouter tout' : 'Écouter la suite'}</button>
        {/if}
      {/if}
      <button type="button" class="outil" class:actif={showAll} aria-pressed={showAll} onclick={() => (showAll = !showAll)}>Traduction</button>
      <button type="button" class="outil" class:actif={latin} aria-pressed={latin} onclick={() => (latin = !latin)}>Lettres latines</button>
    </div>
    <p class="muted petit">Touche une phrase pour l'entendre et la comprendre. Les mots soulignés sont à retenir.</p>

    <div class="carte corps">
      {#each text.paragraphs as paragraph, p (p)}
        <p class="paragraphe" lang={course.language}>
          {#each paragraph as s, k (k)}
            {@const i = starts[p] + k}
            <span
              id="phrase-{i}"
              class="phrase"
              class:ouverte={open === i}
              role="button"
              tabindex="0"
              aria-expanded={open === i}
              onclick={() => openSentence(i)}
              onkeydown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  openSentence(i);
                }
              }}
              >{#each splitSentence(s.target, text.words) as part, n (n)}{#if part.word}<span class="cle">{part.text}</span>{:else}{part.text}{/if}{/each}</span
            >{' '}
          {/each}
        </p>
        {#if latin}<p class="latin">{paragraph.map((s) => transliterate(s.target)).join(' ')}</p>{/if}
        {#if showAll}<p class="muted traduction">{paragraph.map((s) => s.translation).join(' ')}</p>{/if}
        {#if open !== null && open >= starts[p] && open < starts[p] + paragraph.length}
          {@const s = sentences[open]}
          {@const found = splitSentence(s.target, text.words).flatMap((x) => (x.word ? [x.word] : []))}
          <div class="detail">
            <p class="sens"><Speak text={s.target} /> {s.translation}</p>
            {#if !latin}<p class="latin">{transliterate(s.target)}</p>{/if}
            {#if found.length}
              <ul>
                {#each found as w, n (n)}
                  <li><strong lang={course.language}>{w.lemma}</strong><Speak text={w.lemma} compact /> {w.translation}</li>
                {/each}
              </ul>
            {/if}
          </div>
        {/if}
      {/each}
    </div>

    <details class="carte liste">
      <summary>Les {text.words.length} mots à retenir</summary>
      <ul>
        {#each text.words as w (w.lemma)}
          <li>
            <strong lang={course.language}>{w.lemma}</strong><Speak text={w.lemma} compact />
            {w.translation}{#if w.form !== w.lemma}<span class="muted"> · dans le texte : <span lang={course.language}>{w.form}</span></span>{/if}
          </li>
        {/each}
      </ul>
    </details>

    <h2>As-tu bien compris ?</h2>
    {#each text.questions as q, i (i)}
      <div class="carte question">
        <p class="consigne">{q.question}</p>
        <div class="pile">
          {#each q.choices as c (c)}
            <button
              type="button"
              class="choix"
              class:juste={picked[i] !== null && c === q.answer}
              class:faux={picked[i] === c && c !== q.answer}
              disabled={picked[i] !== null}
              onclick={() => pick(i, c)}>{c}</button
            >
          {/each}
        </div>
        {#if picked[i] !== null}
          <p class="retour" role="status"><strong>{picked[i] === q.answer ? 'Oui !' : 'Non.'}</strong> {q.explanation}</p>
        {/if}
      </div>
    {/each}

    {#if finished}
      <div class="carte bilan">
        <h2>{right} / {text.questions.length}</h2>
        <p>{right === text.questions.length ? 'Tu as tout compris.' : 'Relis les phrases citées, puis passe aux mots.'} Maintenant, retiens les mots du texte.</p>
        <button type="button" class="principal" onclick={startWords}>Retenir les mots</button>
      </div>
    {:else}
      <button type="button" class="secondaire large" onclick={startWords}>Passer directement aux mots</button>
    {/if}

    {#if rules.length}
      <p class="muted petit lecons">
        Leçons utiles pour ce texte :
        {#each rules as r, i (r.id)}{#if i}{', '}{/if}<button type="button" class="lien" onclick={() => onOpenRule(r.id)}>{r.title}</button>{/each}
      </p>
    {/if}
  </article>
{/if}

<style>
  h1 { margin-bottom: 0; }
  .sous-titre { margin: 0 0 10px; }
  .lu { font-size: 0.85rem; font-weight: 700; color: var(--vert); }
  .petit { font-size: 0.9rem; }
  .outils { display: flex; flex-wrap: wrap; gap: 8px; }
  .outil { min-height: 44px; padding: 6px 14px; border-radius: 999px; border: 1px solid var(--bleu); background: var(--carte); color: var(--bleu); font-size: 0.95rem; }
  .outil.actif { background: var(--bleu); color: var(--carte); }
  .paragraphe { font-size: 1.2rem; line-height: 1.75; margin: 0 0 10px; }
  .phrase { cursor: pointer; border-radius: 6px; padding: 2px 0; -webkit-box-decoration-break: clone; box-decoration-break: clone; }
  .phrase.ouverte { background: var(--jaune-clair); box-shadow: 0 0 0 3px var(--jaune-clair); }
  .phrase:focus-visible { outline: 2px solid var(--bleu); }
  .cle { text-decoration: underline; text-decoration-color: var(--bleu); text-decoration-thickness: 2px; text-underline-offset: 5px; }
  .latin { color: var(--discret); margin: 0 0 10px; }
  .traduction { margin: 0 0 18px; }
  .detail { background: var(--bleu-clair); border-radius: 12px; padding: 10px 12px; margin: 0 0 16px; }
  .detail p { margin: 0 0 6px; }
  .detail .sens { font-weight: 600; }
  .detail ul, .liste ul { margin: 8px 0 0; padding: 0; list-style: none; }
  .detail li { padding: 3px 0; }
  .liste li { padding: 6px 0; border-bottom: 1px solid var(--bord); }
  .liste li:last-child { border-bottom: none; }
  summary { cursor: pointer; font-weight: 600; color: var(--bleu); min-height: 32px; }
  .consigne { font-weight: 600; margin-top: 0; }
  .choix { background: var(--bleu-clair); color: var(--texte); border-color: var(--bord); text-align: left; }
  .choix:disabled { opacity: 0.55; }
  .choix.juste { background: var(--vert-clair); border-color: var(--vert); opacity: 1; }
  .choix.faux { background: var(--rouge-clair); border-color: var(--rouge); opacity: 1; }
  .retour { margin: 12px 0 0; }
  .bilan { text-align: center; }
  .large { width: 100%; }
  .lecons { margin-top: 18px; }
  .lecons .lien { font-size: inherit; text-align: left; }
</style>
