import { afterEach, describe, expect, it } from 'vitest';
import { ROMANIAN, courseNameLower, setCourse } from '../src/lib/course.svelte';
import type { Exercise } from '../src/lib/content/types';
import { letterDiff } from '../src/lib/grading/diff';
import { grade } from '../src/lib/grading/grade';
import { inline } from '../src/lib/markdown';
import { buildDailySession } from '../src/lib/session';
import { noVoiceHelp } from '../src/lib/speech.svelte';
import { transliterate } from '../src/lib/translit';

const MAP = { к: 'k', њ: 'nj', и: 'i', г: 'g', а: 'a', љ: 'lj', у: 'u', б: 'b', в: 'v', џ: 'dž', е: 'e', м: 'm' };

afterEach(() => setCourse(ROMANIAN));

describe('transliterate', () => {
  it('majuscules, lettres doubles et ponctuation', () => {
    expect(transliterate('Књига', MAP)).toBe('Knjiga');
    expect(transliterate('Љубав', MAP)).toBe('Ljubav');
    expect(transliterate('ЉУБАВ', MAP)).toBe('LJUBAV');
    expect(transliterate('Џем!', MAP)).toBe('Džem!');
  });
  it('vide pour un cours en lettres latines', () => {
    expect(transliterate('casă')).toBe('');
  });
});

describe('dictée en cyrillique', () => {
  const ex = { accepted_answers: ['кућа'] };
  it('ignore la casse, refuse une autre lettre', () => {
    expect(grade(ex, 'Кућа ').correct).toBe(true);
    expect(grade(ex, 'куча').correct).toBe(false);
    expect(grade(ex, 'kuća').correct).toBe(false); // lettres latines
  });
  it('montre la lettre fausse', () => {
    const d = letterDiff('куча', 'кућа');
    expect(d.answer.filter((t) => !t.ok).map((t) => t.text)).toEqual(['ч']);
    expect(d.expected.filter((t) => !t.ok).map((t) => t.text)).toEqual(['ћ']);
  });
  it('montre la lettre oubliée', () => {
    const d = letterDiff('маа', 'мама');
    expect(d.answer.every((t) => t.ok)).toBe(true);
    expect(d.expected.filter((t) => !t.ok)).toHaveLength(1);
  });
});

describe('fiches', () => {
  it("n'affiche jamais de cyrillique en italique", () => {
    expect(inline('*тата*')).toBe('<em class="droit">тата</em>');
    expect(inline('*casă*')).toBe('<em>casă</em>');
  });
});

describe('buildDailySession', () => {
  const ex = (id: string, rule_id: string) => ({ id, rule_id, type: 'ecoute_choix' }) as Exercise;
  const pool = [
    ...Array.from({ length: 6 }, (_, i) => ex(`A${i}`, 'R01')),
    ...Array.from({ length: 10 }, (_, i) => ex(`B${i}`, 'R02')),
  ];
  const due = Array.from({ length: 6 }, (_, i) => ({ exercise_id: `A${i}`, rule_id: 'R01' }));
  const seen = new Set(due.map((d) => d.exercise_id));

  it('au plus 4 révisions, le reste vient de la leçon en cours', () => {
    const s = buildDailySession(pool, due, 'R02', seen, new Map());
    expect(s).toHaveLength(8);
    expect(s.filter((i) => i.reviewOf)).toHaveLength(4);
    expect(s.filter((i) => i.exercise.rule_id === 'R02')).toHaveLength(4);
    expect(new Set(s.map((i) => i.exercise.id)).size).toBe(8);
  });
  it('complète avec les autres révisions, sans réviser deux fois la même carte', () => {
    const s = buildDailySession(pool.slice(0, 6), due, null, seen, new Map());
    const reviewed = s.map((i) => i.reviewOf).filter(Boolean);
    expect(s).toHaveLength(6);
    expect(new Set(reviewed).size).toBe(reviewed.length);
  });
  it("jamais vide dès qu'un exercice a été vu", () => {
    expect(buildDailySession(pool.slice(0, 6), [], null, seen, new Map())).toHaveLength(6);
  });
});

describe('nom de la langue dans l’interface', () => {
  it('en français, même si le cours est enseigné depuis une autre langue', () => {
    expect(courseNameLower()).toBe('roumain');
    setCourse({ ...ROMANIAN, language: 'sr', source_language: 'ro', name: 'Sârbă', speech_lang: 'sr-RS' });
    expect(courseNameLower()).toBe('serbe');
    expect(noVoiceHelp()).toContain('Pas de voix pour le serbe');
    expect(noVoiceHelp()).toContain('› Serbe.');
  });
});
