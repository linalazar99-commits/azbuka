/** Liste des leçons (les « règles » du contenu) : tri par niveau et filtre par niveau. */
import type { Rule } from './content/types';

/** Toujours par niveau (A1, A2, B1…), puis dans l'ordre du programme. */
export function sortLessons(rules: readonly Rule[]): Rule[] {
  return [...rules].sort((a, b) => a.level.localeCompare(b.level) || a.order - b.order);
}

/** Niveaux présents dans le contenu, dans l'ordre. */
export function lessonLevels(rules: readonly Rule[]): string[] {
  return [...new Set(rules.map((r) => r.level))].sort();
}

/** Aucun niveau choisi : toutes les leçons. Sinon, seulement celles des niveaux choisis, triées par niveau. */
export function filterLessons(rules: readonly Rule[], levels: ReadonlySet<string>): Rule[] {
  return sortLessons(levels.size ? rules.filter((r) => levels.has(r.level)) : rules);
}

const LEVELS_KEY = 'azbuka-niveaux';

/** null : la personne n'a encore rien choisi (l'accueil montre alors le niveau de sa leçon en cours). */
export function loadLevelFilter(): Set<string> | null {
  try {
    const raw = JSON.parse(localStorage.getItem(LEVELS_KEY) ?? 'null');
    return Array.isArray(raw) ? new Set(raw.filter((x) => typeof x === 'string')) : null;
  } catch {
    return null;
  }
}

export function saveLevelFilter(levels: ReadonlySet<string>): void {
  localStorage.setItem(LEVELS_KEY, JSON.stringify([...levels]));
}
