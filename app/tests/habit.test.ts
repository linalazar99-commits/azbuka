import { describe, expect, it } from 'vitest';
import type { Exercise, Rule } from '../src/lib/content/types';
import { buildHabit, currentLesson, letterProgress, lettersUpTo, localDay, wordsRead } from '../src/lib/habit';
import { ruleMastery } from '../src/lib/progress';
import type { AnswerRecord } from '../src/lib/storage/types';

const NOW = new Date(2026, 11, 28, 18, 0); // lundi 28 décembre 2026, heure locale
const GOAL = 2;
let n = 0;

function answer(date: Date, changes: Partial<AnswerRecord> = {}): AnswerRecord {
  n += 1;
  return {
    id: `a${n}`, profile_id: 'p', language: 'sr', date: date.toISOString(), exercise_id: 'E00001', rule_id: 'R01',
    answer: '', correct: true, error_type: 'aucune', duration_ms: 1, ...changes,
  } as AnswerRecord;
}

/** Jours où l'objectif est atteint, comptés à partir d'aujourd'hui (0 = aujourd'hui, 1 = hier…). */
function practised(...daysAgo: number[]): AnswerRecord[] {
  return daysAgo.flatMap((d) =>
    Array.from({ length: GOAL }, (_, i) => answer(new Date(2026, 11, 28 - d, 9, i))),
  );
}

const habit = (answers: AnswerRecord[]) => buildHabit(answers, GOAL, NOW);

describe('buildHabit', () => {
  it('rien au début', () => {
    expect(habit([])).toMatchObject({ todayCount: 0, doneToday: false, streak: 0, totalDays: 0 });
  });

  it("l'objectif du jour demande assez de réponses", () => {
    const one = habit([answer(NOW)]);
    expect(one).toMatchObject({ todayCount: 1, doneToday: false, totalDays: 0 });
    expect(habit(practised(0))).toMatchObject({ todayCount: 2, doneToday: true, streak: 1, totalDays: 1 });
  });

  it('les réponses fausses comptent : c’est la pratique qui valide la journée', () => {
    expect(habit([answer(NOW, { correct: false }), answer(NOW, { correct: false })]).doneToday).toBe(true);
  });

  it("aujourd'hui pas encore fait ne casse pas la série", () => {
    expect(habit(practised(1, 2, 3)).streak).toBe(3);
  });

  it('un jour manqué ne casse pas la série, même plusieurs fois', () => {
    expect(habit(practised(0, 2, 3)).streak).toBe(3);
    expect(habit(practised(0, 2, 4, 6)).streak).toBe(4);
    expect(habit(practised(2, 3)).streak).toBe(2); // hier manqué, aujourd'hui encore possible
  });

  it('deux jours manqués de suite finissent la série, mais le total reste', () => {
    expect(habit(practised(0, 3, 4, 5))).toMatchObject({ streak: 1, totalDays: 4 });
    expect(habit(practised(3, 4))).toMatchObject({ streak: 0, totalDays: 2 });
  });

  it("la semaine finit aujourd'hui", () => {
    const { week } = habit(practised(0, 2));
    expect(week.map((d) => d.label).join('')).toBe('MMJVSDL');
    expect(week.map((d) => d.done)).toEqual([false, false, false, false, true, false, true]);
    expect(week[6]).toMatchObject({ today: true, key: '2026-12-28' });
  });

  it("compte le jour local, y compris au changement d'heure", () => {
    expect(localDay(new Date(2026, 11, 28, 23, 59))).toBe('2026-12-28');
    const now = new Date(2026, 2, 31, 12); // après le passage à l'heure d'été (29 mars 2026)
    const answers = [28, 29, 30, 31].flatMap((d) => [answer(new Date(2026, 2, d, 0, 5)), answer(new Date(2026, 2, d, 23, 50))]);
    expect(buildHabit(answers, GOAL, now)).toMatchObject({ streak: 4, totalDays: 4 });
  });
});

const rule = (id: string, order: number, letters?: string[]) => ({ id, order, level: 'A1', letters }) as Rule;
const RULES = [rule('R01', 1, ['А', 'М']), rule('R02', 2, ['Н']), rule('R07', 7)];
const ex = (id: string, target: string, word_ids: string[], rule_id = 'R01') => ({ id, target, word_ids, rule_id }) as Exercise;
const EXERCISES = [ex('E1', 'мама', ['W1']), ex('E2', 'Ја', ['W2']), ex('E3', 'она', ['W3'], 'R02')];

describe('letterProgress', () => {
  it('une lettre est lue après 3 réponses justes sans aide', () => {
    const answers = [
      answer(NOW, { exercise_id: 'E1' }),
      answer(NOW, { exercise_id: 'E1' }),
      answer(NOW, { exercise_id: 'E3' }),
      answer(NOW, { exercise_id: 'E3', correct: false }),
      answer(NOW, { exercise_id: 'E3', hint_used: true }),
    ];
    expect(letterProgress(RULES, EXERCISES, answers)).toEqual([
      { letter: 'А', ruleId: 'R01', count: 3, learned: true }, // мама ne compte qu'une fois par réponse
      { letter: 'М', ruleId: 'R01', count: 2, learned: false },
      { letter: 'Н', ruleId: 'R02', count: 1, learned: false },
    ]);
  });
  it("vide pour un cours sans leçon d'alphabet", () => {
    expect(letterProgress([rule('R01', 1)], EXERCISES, [answer(NOW, { exercise_id: 'E1' })])).toEqual([]);
  });
});

describe('mots, clavier et leçon en cours', () => {
  it('compte les mots différents', () => {
    const answers = ['E1', 'E1', 'E2', 'E9'].map((exercise_id) => answer(NOW, { exercise_id }));
    expect(wordsRead(EXERCISES, answers)).toBe(2);
  });
  it("limite le clavier aux lettres vues, sauf hors de l'alphabet", () => {
    expect([...lettersUpTo(RULES, 'R01')!]).toEqual(['а', 'м']);
    expect([...lettersUpTo(RULES, 'R02')!]).toEqual(['а', 'м', 'н']);
    expect(lettersUpTo(RULES, 'R07')).toBeNull();
  });
  it('prend la première leçon non acquise qui a des exercices', () => {
    const done = Array.from({ length: 24 }, (_, i) => answer(new Date(2026, 11, 20, 9, i)));
    const mastery = new Map(RULES.map((r) => [r.id, ruleMastery(r.id, done)]));
    expect(currentLesson(RULES, mastery, new Map([['R01', 5], ['R02', 0], ['R07', 3]]))?.id).toBe('R07');
    expect(currentLesson(RULES, mastery, new Map([['R01', 5]]))).toBeNull();
  });
});
