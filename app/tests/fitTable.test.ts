import { afterEach, describe, expect, it, vi } from 'vitest';
import { fitTable } from '../src/lib/fitTable';

/** Tableau factice : sa largeur dépend de la présentation choisie. */
function fake(normal: number, tight: number, screen: number) {
  const classes = new Set<string>();
  return {
    classes,
    clientWidth: screen,
    get scrollWidth() {
      return Math.max(screen, classes.has('empile') ? 0 : classes.has('serre') ? tight : normal);
    },
    classList: {
      add: (c: string) => classes.add(c),
      remove: (...cs: string[]) => cs.forEach((c) => classes.delete(c)),
      replace: (a: string, b: string) => classes.delete(a) && classes.add(b),
    },
  };
}

let resize: () => void;
const start = (n: ReturnType<typeof fake>) => {
  vi.stubGlobal('ResizeObserver', class { constructor(f: () => void) { resize = f; } observe() { resize(); } disconnect() {} });
  vi.stubGlobal('document', {});
  fitTable(n as unknown as HTMLElement);
  return [...n.classes];
};
afterEach(() => vi.unstubAllGlobals());

describe('tableaux des fiches sur un petit écran', () => {
  it('un tableau qui tient garde sa présentation', () => expect(start(fake(300, 250, 320))).toEqual([]));
  it('un peu trop large : on touche le mot, sans icône', () => expect(start(fake(350, 310, 320))).toEqual(['serre']));
  it('beaucoup trop large : une carte par ligne', () => expect(start(fake(500, 400, 320))).toEqual(['empile']));
  it('l’écran tourné, le tableau normal revient', () => {
    const n = fake(500, 400, 320);
    start(n);
    n.clientWidth = 700;
    resize();
    expect([...n.classes]).toEqual([]);
  });
});
