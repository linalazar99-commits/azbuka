/**
 * Cours ouvert (langue apprise, langue source, voix, clavier). Mis à jour au chargement du contenu ;
 * lu par la synthèse vocale, le clavier de lettres spéciales et la comparaison des réponses.
 */
import type { Course } from './content/types';

/** Valeurs par défaut : le cours de roumain (avant chargement, et dans les tests). */
export const ROMANIAN: Course = {
  language: 'ro',
  source_language: 'fr',
  name: 'Roumain',
  speech_lang: 'ro-RO',
  keyboard: ['ă', 'â', 'î', 'ș', 'ț'],
  forbidden_characters: { 'ş': 'ș', 'ţ': 'ț', 'Ş': 'Ș', 'Ţ': 'Ț' },
};

export const course = $state<Course>({ ...ROMANIAN });

export function setCourse(c: Course) {
  course.language = c.language;
  course.source_language = c.source_language;
  course.name = c.name;
  course.speech_lang = c.speech_lang;
  course.keyboard = c.keyboard ?? [];
  course.forbidden_characters = c.forbidden_characters ?? {};
  course.transliteration = c.transliteration;
  course.daily_goal = c.daily_goal;
}

/**
 * Nom de la langue apprise dans une phrase de l'interface, donc en français : « En roumain… », « En serbe… ».
 * Le nom du cours (`name`) est dans la langue source, par exemple « Sârbă » : il ne sert que de repli.
 */
export function courseNameLower(c: Course = course): string {
  const fallback = c.name.charAt(0).toLowerCase() + c.name.slice(1);
  try {
    const name = new Intl.DisplayNames(['fr'], { type: 'language', fallback: 'none' }).of(c.language);
    return name ?? fallback;
  } catch {
    return fallback;
  }
}
