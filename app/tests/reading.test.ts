import { describe, expect, it } from 'vitest';
import type { ReadingText } from '../src/lib/content/types';
import { buildHabit } from '../src/lib/habit';
import { buildWordRound, readingWork, sortTexts, splitSentence, textProgress } from '../src/lib/reading';
import type { ReadingRecord } from '../src/lib/storage/types';

const w = (form: string, lemma: string, translation: string) => ({ form, lemma, translation });
const text: ReadingText = {
  id: 'T01', level: 'A1', order: 1, title: 'Моја породица', title_translation: 'Familia mea', rules: ['R07'], status: 'valide',
  paragraphs: [[
    { target: 'Имам мужа, ћерку и сина.', translation: 'Am un soț, o fiică și un fiu.' },
    { target: 'Синанова кућа је код реке.', translation: 'Casa lui Sinan este lângă râu.' },
  ], [{ target: 'Дошао је за време кише.', translation: 'A venit în timpul ploii.' }]],
  words: [w('мужа', 'муж', 'soț'), w('ћерку', 'ћерка', 'fiică'), w('сина', 'син', 'fiu, băiat'), w('кућа', 'кућа', 'casă'),
    w('реке', 'река', 'râu'), w('за време', 'за време', 'în timpul'), w('кише', 'киша', 'ploaie'), w('дошао', 'доћи', 'a veni, băiat')],
  questions: [{ question: '?', choices: ['a', 'b'], answer: 'a', explanation: 'x' }],
};
const rec = (n: number, r: Partial<ReadingRecord>): ReadingRecord => ({ id: `t${n}`, profile_id: 'p', language: 'sr', text_id: 'T01', date: `2026-12-2${n}T10:00:00Z`, ...r });

describe('mots repérés dans une phrase', () => {
  it('souligne la forme exacte, sans couper dans un autre mot', () => {
    expect(splitSentence('Имам мужа, ћерку и сина.', text.words).filter((p) => p.word).map((p) => p.word!.lemma)).toEqual(['муж', 'ћерка', 'син']);
    expect(splitSentence('Синанова кућа је код реке.', text.words).filter((p) => p.word).map((p) => p.text)).toEqual(['кућа', 'реке']);
  });

  it('garde la phrase entière, majuscules et expressions comprises', () => {
    const parts = splitSentence('Дошао је за време кише.', text.words);
    expect(parts.map((p) => p.text).join('')).toBe('Дошао је за време кише.');
    expect(parts.filter((p) => p.word).map((p) => p.text)).toEqual(['Дошао', 'за време', 'кише']);
  });
});

describe('avancement par texte', () => {
  it('garde le dernier résultat de chaque mot', () => {
    const p = textProgress('T01', [rec(3, { known: ['син'] }), rec(1, { questions: { right: 1, total: 1 } }), rec(2, { known: ['муж'], missed: ['син'] }), rec(4, { text_id: 'T02', missed: ['муж'] })]);
    expect(p.read).toBe(true);
    expect([...p.known].sort()).toEqual(['муж', 'син']);
    expect(p.missed.size).toBe(0);
  });

  it('un texte jamais ouvert est vide', () => {
    expect(textProgress('T09', [rec(1, { known: ['син'] })])).toMatchObject({ read: false, questions: null });
  });

  it('compte pour l’objectif du jour', () => {
    const now = new Date('2026-12-21T12:00:00Z');
    const work = readingWork([rec(1, { questions: { right: 2, total: 3 } }), rec(1, { known: ['а', 'б', 'в', 'г'], missed: ['д'] })]);
    expect(buildHabit([], 8, now, work)).toMatchObject({ todayCount: 8, doneToday: true });
    expect(buildHabit([], 8, now).todayCount).toBe(0);
  });
});

describe('série de mots', () => {
  it('commence par les mots manqués, puis les nouveaux', () => {
    const p = textProgress('T01', [rec(1, { known: ['муж', 'ћерка', 'кућа', 'река', 'киша'], missed: ['син'] })]);
    const lemmas = buildWordRound(text, p, 3).map((q) => q.word.lemma).sort();
    expect(lemmas).toEqual(['доћи', 'за време', 'син'].sort());
  });

  it('demande le sens d’un mot nouveau, et le mot serbe quand il est déjà su', () => {
    const p = textProgress('T01', [rec(1, { known: ['муж'] })]);
    for (const q of buildWordRound(text, p, 8)) {
      expect(q.ask).toBe(q.word.lemma === 'муж' ? 'mot' : 'sens');
      expect(q.answer).toBe(q.ask === 'mot' ? q.word.lemma : q.word.translation);
      expect(q.choices).toContain(q.answer);
      expect(new Set(q.choices).size).toBe(4);
      expect(q.context?.target).toBeTruthy();
    }
  });

  it('ne propose jamais deux mots de sens voisin ensemble', () => {
    for (let i = 0; i < 40; i++) {
      for (const q of buildWordRound(text, textProgress('T01', []), 8)) {
        expect(q.choices.filter((c) => c.includes('băiat')).length).toBeLessThan(2);
      }
    }
  });
});

it('range les textes par niveau', () => {
  expect(sortTexts([{ ...text, id: 'T06', level: 'A2', order: 6 }, text]).map((t) => t.id)).toEqual(['T01', 'T06']);
});
