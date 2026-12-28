/** Lecture en lettres latines d'un texte écrit dans un autre alphabet (serbe : « књига » → « knjiga »). */
import { course } from './course.svelte';

const isCapital = (c: string) => c !== c.toLowerCase();

export function transliterate(text: string, map: Record<string, string> | undefined = course.transliteration): string {
  if (!map) return '';
  const letters = [...text.normalize('NFC')];
  return letters
    .map((ch, i) => {
      const latin = map[ch.toLowerCase()];
      if (latin === undefined) return ch;
      if (!isCapital(ch)) return latin;
      // « Љубав » → « Ljubav », mais « ЉУБАВ » → « LJUBAV »
      const neighbour = letters[i + 1] ?? letters[i - 1] ?? '';
      return isCapital(neighbour) ? latin.toUpperCase() : latin.charAt(0).toUpperCase() + latin.slice(1);
    })
    .join('');
}
