<script lang="ts">
  /** Accueil : cours, profil, révisions du jour, liste des règles avec la maîtrise de chacune. */
  import type { CoursesIndex, ReadingText, Rule } from '../lib/content/types';
  import { course } from '../lib/course.svelte';
  import type { RuleMastery } from '../lib/progress';
  import type { RuleStats } from '../lib/stats';
  import type { Rhythm } from '../lib/habit';
  import { textProgress } from '../lib/reading';
  import type { ReadingRecord } from '../lib/storage/types';
  import RhythmCard from './RhythmCard.svelte';
  import RuleProgress from './RuleProgress.svelte';
  import { filterLessons, lessonLevels, loadLevelFilter, saveLevelFilter } from '../lib/lessons';

  let {
    rules,
    texts = [],
    readings = [],
    onText = () => {},
    mastery,
    exerciseCounts,
    stats,
    profileName,
    dueTotal,
    showReminder,
    onOpen,
    onPractice,
    onReview,
    onStats,
    onProfiles,
    onBackup,
    courses = [],
    onCourse = () => {},
    rhythm = null,
    onStart = () => {},
  }: {
    rules: Rule[];
    /** Textes à lire, dans l'ordre, et le travail déjà fait dessus. */
    texts?: ReadingText[];
    readings?: ReadingRecord[];
    onText?: (id: string) => void;
    mastery: Map<string, RuleMastery>;
    exerciseCounts: Map<string, number>;
    stats: Map<string, RuleStats>;
    profileName: string;
    dueTotal: number;
    showReminder: boolean;
    onOpen: (id: string) => void;
    onPractice: (id: string) => void;
    onReview: () => void;
    onStats: () => void;
    onProfiles: () => void;
    onBackup: () => void;
    /** Cours publiés ; le choix n'apparaît que s'il y en a plusieurs. */
    courses?: CoursesIndex['courses'];
    onCourse?: (language: string) => void;
    /** Séance du jour (cours qui ont un objectif du jour). */
    rhythm?: Rhythm | null;
    onStart?: () => void;
  } = $props();

  const known = $derived(new Set(rules.map((r) => r.id)));
  const levels = $derived(lessonLevels(rules));
  // svelte-ignore state_referenced_locally
  let chosen = $state(loadLevelFilter() ?? new Set(rhythm?.lesson ? [rhythm.lesson.level] : []));
  const picked = $derived([...chosen].filter((l) => levels.includes(l)));
  const shown = $derived(filterLessons(rules, new Set(picked)));

  const shownTexts = $derived(texts.filter((t) => !picked.length || picked.includes(t.level)));
  const textStates = $derived(new Map(texts.map((t) => [t.id, textProgress(t.id, readings)])));

  /** Onglet ouvert, retrouvé en revenant d'un texte (simple préférence d'affichage). */
  const TAB_KEY = 'azbuka-onglet';
  let tab = $state<'lecons' | 'textes'>(localStorage.getItem(TAB_KEY) === 'textes' ? 'textes' : 'lecons');
  function openTab(t: 'lecons' | 'textes') {
    tab = t;
    localStorage.setItem(TAB_KEY, t);
  }

  const KINDS = { alphabet: 'Alphabet', grammaire: 'Grammaire', vocabulaire: 'Vocabulaire' };

  function toggle(level: string) {
    const next = new Set(chosen);
    if (next.has(level)) next.delete(level);
    else next.add(level);
    chosen = next;
    saveLevelFilter(next);
  }

  /** Prérequis présents dans le contenu et pas encore acquis (les règles absentes sont ignorées). */
  function missing(rule: Rule): Rule[] {
    return rule.prerequisites
      .filter((id) => known.has(id) && !mastery.get(id)?.acquired)
      .map((id) => rules.find((r) => r.id === id)!);
  }
</script>

<div class="haut">
  <h1 class="titre">Azbuka · {course.name}</h1>
  <nav class="icones" aria-label="Menu">
    <button type="button" class="icone" onclick={onStats} aria-label="Statistiques" title="Statistiques">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20V10M10 20V4M16 20v-7M22 20H2" /></svg>
    </button>
    <button type="button" class="icone" onclick={onBackup} aria-label="Sauvegarde" title="Sauvegarde">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h11l3 3v15H5zM8 3v6h8V3M8 21v-7h8v7" /></svg>
    </button>
    <button type="button" class="icone" onclick={onProfiles} aria-label="Changer de profil" title="Profils">
      <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="4" /><path d="M4 21c1-4.5 4-6.5 8-6.5s7 2 8 6.5" /></svg>
    </button>
  </nav>
</div>
<p class="muted profil-actuel">Profil : {profileName}</p>

{#if courses.length > 1}
  <div class="filtres" role="group" aria-label="Langue apprise">
    <span class="muted">Langue :</span>
    {#each courses as c (c.language)}
      <button
        type="button"
        class="filtre"
        class:actif={c.language === course.language}
        aria-pressed={c.language === course.language}
        onclick={() => c.language !== course.language && onCourse(c.language)}>{c.name}</button
      >
    {/each}
  </div>
{/if}

{#if showReminder}
  <p class="rappel">
    Ta dernière sauvegarde date de plus d'un mois.
    <button type="button" class="lien" onclick={onBackup}>Sauvegarder ma progression</button>
  </p>
{/if}

{#if rhythm}
  <RhythmCard {rhythm} {onStart} {onOpen} />
{/if}

{#if dueTotal > 0}
  <section class="carte revisions">
    <h2>Révisions du jour</h2>
    <p>{dueTotal} exercice{dueTotal > 1 ? 's' : ''} à revoir pour ne pas oublier.</p>
    <button type="button" class="principal" onclick={onReview}>Réviser</button>
  </section>
{/if}

{#if levels.length > 1}
  <div class="filtres" role="group" aria-label="Niveaux affichés">
    <span class="muted">Niveaux :</span>
    {#each levels as level (level)}
      <button type="button" class="filtre" class:actif={chosen.has(level)} aria-pressed={chosen.has(level)} onclick={() => toggle(level)}>{level}</button>
    {/each}
  </div>
{/if}

{#if texts.length}
  <div class="onglets" role="group" aria-label="Leçons ou textes">
    <button type="button" class:actif={tab === 'lecons'} aria-pressed={tab === 'lecons'} onclick={() => openTab('lecons')}>Leçons ({shown.length})</button>
    <button type="button" class:actif={tab === 'textes'} aria-pressed={tab === 'textes'} onclick={() => openTab('textes')}>Textes à lire ({shownTexts.length})</button>
  </div>
{/if}

{#if tab === 'textes' && texts.length}
  {#each shownTexts as t (t.id)}
    {@const p = textStates.get(t.id)!}
    <section class="carte regle">
      <p class="ligne entete">
        <span class="badge">{t.level}</span>
        {#if p.read}<span class="acquise">Lu</span>{/if}
        {#if p.known.size + p.missed.size > 0}<span class="due">{p.known.size} mot{p.known.size > 1 ? 's' : ''} su{p.known.size > 1 ? 's' : ''} sur {t.words.length}</span>{/if}
      </p>
      <h2 lang={course.language} class="titre-texte">{t.title}</h2>
      <p class="muted sous-titre">{t.title_translation}</p>
      <button type="button" class={p.read ? 'secondaire large' : 'principal'} onclick={() => onText(t.id)}>{p.read ? 'Relire et revoir les mots' : 'Lire le texte'}</button>
    </section>
  {/each}
{:else}
{#each shown as rule (rule.id)}
  {@const m = mastery.get(rule.id)}
  {@const manque = missing(rule)}
  {@const n = exerciseCounts.get(rule.id) ?? 0}
  {#if n === 0}
    <button type="button" class="carte fiche-seule" onclick={() => onOpen(rule.id)}>
      <span class="ligne entete"><span class="badge">{rule.level}</span><span class="muted petit">{KINDS[rule.kind ?? 'grammaire']} · fiche à lire</span></span>
      <span class="titre-fiche">{rule.title}</span>
    </button>
  {:else}
  <section class="carte regle">
    <p class="ligne entete">
      <span class="badge">{rule.level}</span>
      <span class="muted petit">{KINDS[rule.kind ?? 'grammaire']}</span>
      {#if m?.acquired}<span class="acquise">Acquise</span>{/if}
      {#if stats.get(rule.id)?.needsRefresh}<span class="rafraichir">À rafraîchir</span>{/if}
      {#if stats.get(rule.id)?.dueToday}<span class="due">{stats.get(rule.id)?.dueToday} à revoir</span>{/if}
    </p>
    <h2>{rule.title}</h2>
    {#if manque.length}
      <p class="niveau">Pas encore de ton niveau : il vaut mieux voir d'abord {manque.map((r) => `« ${r.title} »`).join(', ')}.</p>
    {/if}
    {#if m && m.total > 0}
      <RuleProgress {m} />
    {/if}
    <div class="pile">
      <button type="button" class="principal" onclick={() => onOpen(rule.id)}>
        {m && m.total > 0 ? 'Relire la fiche' : 'Commencer la leçon'}
      </button>
      {#if m && m.total > 0}
        <button type="button" class="secondaire" onclick={() => onPractice(rule.id)}>S'entraîner directement</button>
      {/if}
    </div>
  </section>
  {/if}
{/each}
{/if}

<style>
  .haut { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .titre { color: var(--bleu); }
  .icones { display: flex; gap: 6px; }
  .icone { width: 44px; height: 44px; padding: 0; border-radius: 12px; border: 1px solid var(--bord); background: var(--carte); color: var(--bleu); display: inline-flex; align-items: center; justify-content: center; }
  .icone svg { width: 22px; height: 22px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
  .profil-actuel { margin: -4px 0 10px; font-size: 0.9rem; }
  .filtres { display: flex; align-items: center; gap: 8px; margin: 4px 0 12px; flex-wrap: wrap; }
  .filtre { width: auto; padding: 6px 16px; border-radius: 999px; border: 1px solid var(--bleu); background: var(--carte); color: var(--bleu); font-weight: 700; }
  .filtre.actif { background: var(--bleu); color: var(--carte); }
  .rappel { background: var(--jaune-clair); border-radius: 10px; padding: 8px 10px; font-size: 0.95rem; }
  .revisions { border-color: var(--bleu); background: var(--bleu-clair); }
  .rafraichir, .due { font-size: 0.85rem; font-weight: 700; color: var(--bleu); margin-left: 8px; }
  .entete { margin: 0 0 6px; }
  .acquise { font-size: 0.85rem; font-weight: 700; color: var(--vert); }
  .niveau { background: var(--jaune-clair); border-radius: 10px; padding: 8px 10px; font-size: 0.95rem; }
  .petit { font-size: 0.9rem; }
  .onglets { display: flex; gap: 6px; margin: 4px 0 14px; padding: 4px; border-radius: 14px; background: var(--bleu-clair); }
  .onglets button { flex: 1; min-height: 44px; padding: 8px 6px; border-radius: 10px; background: none; color: var(--bleu); }
  .onglets button.actif { background: var(--carte); box-shadow: var(--ombre); }
  .titre-texte { margin-bottom: 0; }
  .sous-titre { margin: 0 0 12px; }
  .large { width: 100%; }
  /* leçon sans exercices pour l'instant : une ligne à toucher, pour que la liste reste courte */
  .fiche-seule { display: block; width: 100%; text-align: left; padding: 12px 16px; font-weight: 400; color: var(--texte); border: 1px solid var(--bord); }
  .titre-fiche { display: block; font-size: 1.1rem; font-weight: 700; line-height: 1.3; }
</style>
