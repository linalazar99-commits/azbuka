import { describe, expect, it } from 'vitest';
import { existsSync, readFileSync } from 'node:fs';
import type { ContentBundle } from '../src/lib/content/types';
import { soundKey } from '../src/lib/recordings.svelte';
import { cleanForSpeech } from '../src/lib/speech.svelte';

const file = (f: string) => new URL(`../public/${f}`, import.meta.url);
const read = (f: string) => JSON.parse(readFileSync(file(f), 'utf-8'));

/** Les textes sont listés par pipeline/audio.py ; on vérifie ici, avec le code de l'appli, qu'elle les retrouve tous. */
describe('enregistrements livrés', () => {
  const bundle = read('content/sr.json') as ContentBundle;
  const files = read('audio/index.json') as Record<string, string>;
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

  it('tous les fichiers existent', () => {
    expect(Object.values(files).filter((f) => !existsSync(file(`audio/${f}`)))).toEqual([]);
  });
});
