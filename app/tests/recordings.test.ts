import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import type { ContentBundle } from '../src/lib/content/types';
import { type Clip, soundKey } from '../src/lib/recordings.svelte';
import { cleanForSpeech } from '../src/lib/speech.svelte';

const file = (f: string) => new URL(`../public/${f}`, import.meta.url);
const read = (f: string) => JSON.parse(readFileSync(file(f), 'utf-8'));

/** Les textes sont listés par pipeline/audio.py ; on vérifie ici, avec le code de l'appli, qu'elle les retrouve tous. */
describe('enregistrements livrés', () => {
  const bundle = read('content/sr.json') as ContentBundle;
  const files = read('audio/index.json') as Record<string, Clip>;
  const missing = (texts: string[]) =>
    texts.filter((t) => /[\u0400-\u04ff]/.test(cleanForSpeech(t)) && !files[soundKey(cleanForSpeech(t))]);

  it('chaque mot et chaque exercice a le sien', () => {
    expect(missing(bundle.words.map((w) => w.lemma))).toEqual([]);
    expect(missing(bundle.exercises.map((e) => e.target))).toEqual([]);
    expect(missing(bundle.exercises.filter((e) => e.type === 'lecture_son').flatMap((e) => e.choices ?? []))).toEqual([]);
  });

  it('chaque bouton 🔊 des leçons aussi', () => {
    const texts = bundle.rules.flatMap((r) => [
      ...[r.forms_table, ...(r.more_tables ?? [])].flatMap((t) =>
        t ? t.rows.flatMap((row) => (t.target_columns ?? []).map((i) => row[i] ?? '')) : [],
      ),
      ...(r.examples ?? []).map((e) => e.target),
      ...r.typical_errors.map((e) => e.right),
      ...(r.pronunciation ?? []).map((p) => p.example ?? ''),
    ]);
    expect(texts.length).toBeGreaterThan(100);
    expect(missing(texts)).toEqual([]);
  });

  it('chaque titre, chaque phrase et chaque mot des textes à lire aussi', () => {
    expect(bundle.texts.length).toBe(25);
    const texts = bundle.texts.flatMap((t) => [t.title, ...t.paragraphs.flat().map((x) => x.target), ...t.words.map((w) => w.lemma)]);
    expect(missing(texts)).toEqual([]);
  });

  it('chaque son est à sa place dans le paquet de sa leçon : les MP3 se suivent, sans trou', () => {
    const byPack = new Map<string, Clip[]>();
    for (const c of Object.values(files)) byPack.set(c[0], [...(byPack.get(c[0]) ?? []), c]);
    for (const [name, clips] of byPack) {
      const data = readFileSync(file(`audio/${name}`));
      let end = 0;
      for (const [, start, length] of clips.sort((a, b) => a[1] - b[1])) {
        expect(start).toBe(end);
        expect(data.subarray(start, start + 3).toString('latin1')).toBe('ID3'); // en-tête d'un fichier MP3
        end = start + length;
      }
      expect(end).toBe(data.length);
    }
  });
});
