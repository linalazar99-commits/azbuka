/**
 * Rythme quotidien (cours qui ont un `daily_goal`) : objectif du jour, semaine, série, lettres et mots lus.
 *
 * Principes : donner envie de revenir, sans piéger.
 * - L'objectif est petit (une séance) et, une fois atteint, l'appli dit que c'est fini pour aujourd'hui.
 * - Un jour manqué ne casse pas la série ; deux jours de suite, si. Le total de jours, lui, ne baisse jamais.
 * - On montre un vrai progrès (lettres et mots lus), pas des points.
 *
 * Tout se calcule à partir des réponses : rien de plus à stocker, à exporter ou à migrer.
 */
import type { Exercise, Rule, RuleId } from './content/types';
import type { RuleMastery } from './progress';
import type { AnswerRecord } from './storage/types';

/** Une lettre est « lue » après ce nombre de réponses justes, sans aide, sur des mots qui la contiennent. */
export const LETTER_GOAL = 3;
/** Jours manqués de suite qui terminent une série. */
export const BREAK_AFTER = 2;

export interface HabitDay {
  key: string;
  /** Initiale du jour (L, M, M, J, V, S, D). */
  label: string;
  done: boolean;
  today: boolean;
}

export interface Habit {
  goal: number;
  todayCount: number;
  doneToday: boolean;
  /** Les 7 derniers jours, aujourd'hui en dernier. */
  week: HabitDay[];
  /** Jours de pratique à la suite. */
  streak: number;
  /** Tous les jours de pratique, depuis le début. */
  totalDays: number;
}

/** Jour local (et non UTC) : une séance à 23 h 30 compte pour le jour vécu par l'élève. */
export function localDay(d: Date): string {
  const two = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}`;
}

function daysBefore(now: Date, n: number): Date {
  return new Date(now.getFullYear(), now.getMonth(), now.getDate() - n, 12);
}

const INITIALS = ['D', 'L', 'M', 'M', 'J', 'V', 'S'];

/** Travail fait hors des séances (questions et mots d'un texte), compté comme autant d'exercices. */
export interface OtherWork {
  date: string;
  count: number;
}

export function buildHabit(answers: readonly AnswerRecord[], goal: number, now: Date, other: readonly OtherWork[] = []): Habit {
  const counts = new Map<string, number>();
  for (const o of other) {
    const day = localDay(new Date(o.date));
    counts.set(day, (counts.get(day) ?? 0) + o.count);
  }
  for (const a of answers) {
    const day = localDay(new Date(a.date));
    counts.set(day, (counts.get(day) ?? 0) + 1);
  }
  const isDone = (d: Date) => (counts.get(localDay(d)) ?? 0) >= goal;
  const totalDays = [...counts.values()].filter((n) => n >= goal).length;

  // Aujourd'hui, pas encore fait, n'est pas un jour manqué : on part d'hier.
  let streak = 0;
  let missed = 0;
  for (let i = isDone(now) ? 0 : 1; missed < BREAK_AFTER && streak < totalDays; i++) {
    if (isDone(daysBefore(now, i))) {
      streak += 1;
      missed = 0;
    } else {
      missed += 1;
    }
  }

  const todayCount = counts.get(localDay(now)) ?? 0;
  return {
    goal,
    todayCount,
    doneToday: todayCount >= goal,
    week: Array.from({ length: 7 }, (_, i) => {
      const d = daysBefore(now, 6 - i);
      return { key: localDay(d), label: INITIALS[d.getDay()], done: isDone(d), today: i === 6 };
    }),
    streak,
    totalDays,
  };
}

export interface LetterProgress {
  letter: string;
  ruleId: RuleId;
  /** Réponses justes sans aide sur des mots qui contiennent la lettre (au plus LETTER_GOAL). */
  count: number;
  learned: boolean;
}

function successes(exercises: readonly Exercise[], answers: readonly AnswerRecord[]): Exercise[] {
  const byId = new Map(exercises.map((e) => [e.id, e]));
  return answers.filter((a) => a.correct && !a.hint_used).flatMap((a) => byId.get(a.exercise_id) ?? []);
}

/** Lettres des leçons d'alphabet, dans l'ordre des leçons (vide si le cours n'en a pas). */
export function letterProgress(
  rules: readonly Rule[],
  exercises: readonly Exercise[],
  answers: readonly AnswerRecord[],
): LetterProgress[] {
  const counts = new Map<string, number>();
  for (const ex of successes(exercises, answers)) {
    for (const c of new Set(ex.target.toUpperCase())) counts.set(c, (counts.get(c) ?? 0) + 1);
  }
  return [...rules]
    .sort((a, b) => a.order - b.order)
    .flatMap((r) =>
      (r.letters ?? []).map((letter) => {
        const count = Math.min(counts.get(letter) ?? 0, LETTER_GOAL);
        return { letter, ruleId: r.id, count, learned: count >= LETTER_GOAL };
      }),
    );
}

/** Nombre de mots différents rencontrés dans des réponses justes, sans aide. */
export function wordsRead(exercises: readonly Exercise[], answers: readonly AnswerRecord[]): number {
  return new Set(successes(exercises, answers).flatMap((e) => e.word_ids)).size;
}

/** Lettres déjà introduites à la leçon `ruleId`, en minuscules ; null si ce n'est pas une leçon d'alphabet. */
export function lettersUpTo(rules: Iterable<Rule>, ruleId: RuleId): Set<string> | null {
  const all = [...rules];
  const rule = all.find((r) => r.id === ruleId);
  if (!rule?.letters) return null;
  return new Set(all.filter((r) => r.order <= rule.order).flatMap((r) => r.letters ?? []).map((l) => l.toLowerCase()));
}

/** Leçon en cours : la première du programme qui a des exercices et n'est pas encore acquise. */
export function currentLesson(
  rules: readonly Rule[],
  mastery: ReadonlyMap<RuleId, RuleMastery>,
  exerciseCounts: ReadonlyMap<RuleId, number>,
): Rule | null {
  return rules.find((r) => (exerciseCounts.get(r.id) ?? 0) > 0 && !mastery.get(r.id)?.acquired) ?? null;
}

/** Ce que l'accueil et le bilan d'une séance montrent du rythme. */
export interface Rhythm {
  habit: Habit;
  letters: LetterProgress[];
  words: number;
  /** Leçon en cours, et si elle n'a jamais été commencée (on ouvre alors sa fiche). */
  lesson: Rule | null;
  lessonIsNew: boolean;
}
