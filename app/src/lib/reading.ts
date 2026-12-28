/** Textes à lire : mots repérés dans les phrases, série de mots à trouver, avancement par texte. */
import type { ReadingText, TextWord } from './content/types';
import type { ReadingRecord } from './storage/types';

/** Mots par série : court, comme une séance. */
export const WORDS_PER_ROUND = 10;

export interface TextProgress {
  /** Les questions ont été faites au moins une fois. */
  read: boolean;
  /** Dernier résultat aux questions. */
  questions: { right: number; total: number } | null;
  /** Mots dont la dernière tentative est juste. */
  known: Set<string>;
  /** Mots dont la dernière tentative est fausse. */
  missed: Set<string>;
}

export function textProgress(textId: string, readings: readonly ReadingRecord[]): TextProgress {
  const p: TextProgress = { read: false, questions: null, known: new Set(), missed: new Set() };
  for (const r of [...readings].sort((a, b) => a.date.localeCompare(b.date))) {
    if (r.text_id !== textId) continue;
    if (r.questions) {
      p.read = true;
      p.questions = r.questions;
    }
    for (const w of r.known ?? []) {
      p.known.add(w);
      p.missed.delete(w);
    }
    for (const w of r.missed ?? []) {
      p.missed.add(w);
      p.known.delete(w);
    }
  }
  return p;
}

/** Ce travail compte pour l'objectif du jour, une réponse pour un exercice. */
export function readingWork(readings: readonly ReadingRecord[]): { date: string; count: number }[] {
  return readings.map((r) => ({
    date: r.date,
    count: (r.questions?.total ?? 0) + (r.known?.length ?? 0) + (r.missed?.length ?? 0),
  }));
}

export interface SentencePart {
  text: string;
  word?: TextWord;
}

const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

/** Découpe une phrase pour souligner les mots à apprendre, sans couper à l'intérieur d'un autre mot. */
export function splitSentence(sentence: string, words: readonly TextWord[]): SentencePart[] {
  if (!words.length) return [{ text: sentence }];
  const forms = [...words].sort((a, b) => b.form.length - a.form.length);
  const re = new RegExp(`(?<!\\p{L})(${forms.map((w) => escape(w.form)).join('|')})(?!\\p{L})`, 'giu');
  const parts: SentencePart[] = [];
  let last = 0;
  for (const m of sentence.matchAll(re)) {
    if (m.index > last) parts.push({ text: sentence.slice(last, m.index) });
    parts.push({ text: m[0], word: forms.find((w) => w.form.toLowerCase() === m[0].toLowerCase()) });
    last = m.index + m[0].length;
  }
  if (last < sentence.length) parts.push({ text: sentence.slice(last) });
  return parts;
}

export interface WordQuestion {
  word: TextWord;
  /** Trouver le sens d'un mot serbe, ou (mot déjà su) retrouver le mot serbe d'après son sens. */
  ask: 'sens' | 'mot';
  choices: string[];
  answer: string;
  /** Phrase du texte où il se trouve, montrée après la réponse. */
  context: { target: string; translation: string } | null;
}

const meanings = (w: TextWord) => new Set(w.translation.toLowerCase().split(/[,;(]/).map((s) => s.trim()).filter(Boolean));

/** Deux mots de sens voisins (« drum » / « drum, cale ») ne sont pas proposés ensemble. */
function tooClose(a: TextWord, b: TextWord): boolean {
  if (a.lemma === b.lemma) return true;
  const mine = meanings(a);
  return [...meanings(b)].some((m) => mine.has(m));
}

function shuffled<T>(items: readonly T[], random: () => number): T[] {
  const out = [...items];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

/** Une série : d'abord les mots manqués, puis les nouveaux, puis ceux déjà sus. */
export function buildWordRound(text: ReadingText, progress: TextProgress, size = WORDS_PER_ROUND, random: () => number = Math.random): WordQuestion[] {
  const rank = (w: TextWord) => (progress.missed.has(w.lemma) ? 0 : progress.known.has(w.lemma) ? 2 : 1);
  const chosen = shuffled(text.words, random).sort((a, b) => rank(a) - rank(b)).slice(0, size);
  return shuffled(chosen, random).map((word) => {
    const ask = progress.known.has(word.lemma) ? 'mot' : 'sens';
    const show = (w: TextWord) => (ask === 'mot' ? w.lemma : w.translation);
    const others: TextWord[] = [];
    for (const w of shuffled(text.words, random)) {
      if (others.length < 3 && !tooClose(w, word) && !others.some((o) => tooClose(o, w))) others.push(w);
    }
    const context = text.paragraphs.flat().find((s) => splitSentence(s.target, [word]).some((p) => p.word)) ?? null;
    return { word, ask, answer: show(word), choices: shuffled([word, ...others].map(show), random), context };
  });
}

export function sortTexts(texts: readonly ReadingText[]): ReadingText[] {
  return [...texts].sort((a, b) => a.level.localeCompare(b.level) || a.order - b.order);
}
