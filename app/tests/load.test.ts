import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { checkBundle, checkIndex, ContentError, pickCourse } from '../src/lib/content/load';

const read = (f: string) => JSON.parse(readFileSync(new URL(`../public/content/${f}`, import.meta.url), 'utf-8'));

describe('chargement du contenu', () => {
  it('accepte la liste des cours et le bundle produits par le pipeline', () => {
    const index = checkIndex(read('index.json'));
    const sr = index.courses.find((c) => c.language === 'sr')!;
    expect(sr.name).toBe('Sârbă');
    const b = checkBundle(read(sr.file));
    expect(b.language).toBe('sr');
    expect(b.course).toMatchObject({ language: 'sr', source_language: 'ro', speech_lang: 'sr-RS' });
    expect(b.rules.some((r) => r.id === 'R02')).toBe(true);
    expect(b.exercises.every((e) => e.status === 'valide' && e.target && e.translation)).toBe(true);
  });

  it('refuse un autre format', () => {
    expect(() => checkBundle({ format: 'autre' })).toThrow(ContentError);
  });

  it('refuse un bundle plus récent que l’appli', () => {
    expect(() => checkBundle({ format: 'freelingo-content', schema_version: 99, rules: [], words: [], exercises: [] })).toThrow(/plus récent/);
  });

  it('refuse un bundle de l’ancien format (sans description du cours)', () => {
    expect(() => checkBundle({ format: 'freelingo-content', schema_version: 1, rules: [], words: [], exercises: [] })).toThrow(/ancien format/);
  });

  it('lit encore un bundle plus ancien, sans textes à lire (versions 2 et 3)', () => {
    const { texts: _, ...b } = read('sr.json');
    expect(checkBundle({ ...b, schema_version: 2 })).toMatchObject({ language: 'sr', texts: [] });
  });

  it('refuse une liste de cours vide', () => {
    expect(() => checkIndex({ format: 'freelingo-courses', schema_version: 1, courses: [] })).toThrow(/Aucun cours/);
  });
});

describe('choix du cours', () => {
  const index = checkIndex({
    format: 'freelingo-courses',
    schema_version: 1,
    courses: [
      { language: 'es', source_language: 'fr', name: 'Espagnol', content_version: 'a', file: 'es.json' },
      { language: 'ro', source_language: 'fr', name: 'Roumain', content_version: 'b', file: 'ro.json' },
    ],
  });

  it('reprend le cours choisi avant', () => {
    expect(pickCourse(index, 'ro').language).toBe('ro');
  });

  it('prend le premier si le cours choisi n’existe plus (ou rien de choisi)', () => {
    expect(pickCourse(index, 'it').language).toBe('es');
    expect(pickCourse(index, null).language).toBe('es');
  });
});
