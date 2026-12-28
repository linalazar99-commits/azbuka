import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ROMANIAN, setCourse } from '../src/lib/course.svelte';
import { loadRecordings, recordingFor, recordings, soundKey } from '../src/lib/recordings.svelte';
import { settings } from '../src/lib/settings.svelte';
import {
  START_TIMEOUT_MS, canHear, cleanForSpeech, device, findVoice, reportNoSound, retrySound, speak, speechNotice, voiceMissing,
} from '../src/lib/speech.svelte';

class FakeUtterance {
  lang = '';
  voice: unknown = null;
  rate = 1;
  onstart?: () => void;
  onend?: () => void;
  onerror?: (e: { error: string }) => void;
  constructor(public text: string) {}
}

function voice(lang: string, localService = true) {
  return { lang, localService, name: lang } as SpeechSynthesisVoice;
}

function synth(voices: SpeechSynthesisVoice[]) {
  return { getVoices: () => voices, cancel: vi.fn(), speak: vi.fn() } as unknown as SpeechSynthesis & {
    speak: ReturnType<typeof vi.fn>;
  };
}

beforeEach(() => {
  vi.stubGlobal('SpeechSynthesisUtterance', FakeUtterance);
  speechNotice.text = '';
  vi.useFakeTimers();
});
afterEach(() => {
  vi.useRealTimers();
  retrySound();
  recordings.files = {};
  vi.unstubAllGlobals();
  setCourse(ROMANIAN);
});

describe('cleanForSpeech', () => {
  it('retire mise en forme, parenthèses et flèches', () => {
    expect(cleanForSpeech('scaun**ele**')).toBe('scaunele');
    expect(cleanForSpeech('Vreau să dorm. (Je veux dormir.)')).toBe('Vreau să dorm.');
    expect(cleanForSpeech('student → studenți ; carte → cărți')).toBe('student, studenți, carte, cărți');
    expect(cleanForSpeech('eu (je)')).toBe('eu');
    expect(cleanForSpeech('a vrea : vreau, vrei')).toBe('a vrea, vreau, vrei');
  });
});

describe('voiceMissing', () => {
  const synth = (...langs: string[]) => ({ getVoices: () => langs.map((l) => voice(l)) });

  it("dit s'il manque la voix du cours, sans se prononcer tant que la liste est vide", () => {
    expect(voiceMissing(synth('fr-FR'))).toBe(true);
    expect(voiceMissing(synth('fr-FR', 'ro-RO'))).toBe(false);
    expect(voiceMissing(synth())).toBe(false);
  });
});

describe('findVoice', () => {
  it('préfère une voix roumaine locale', () => {
    const v = findVoice([voice('fr-FR'), voice('ro-RO', false), voice('ro_RO')]);
    expect(v?.lang).toBe('ro_RO');
  });
  it('rien si aucune voix roumaine', () => {
    expect(findVoice([voice('fr-FR')])).toBeNull();
  });
});

describe('speak', () => {
  it('lit en roumain avec la voix roumaine', () => {
    const s = synth([voice('fr-FR'), voice('ro-RO')]);
    expect(speak('Casa este mare.', s)).toBe('ok');
    const u = s.speak.mock.calls[0][0] as FakeUtterance;
    expect(u.lang).toBe('ro-RO');
    expect((u.voice as SpeechSynthesisVoice).lang).toBe('ro-RO');
    expect(u.text).toBe('Casa este mare.');
  });

  it('prévient au lieu de lire avec une voix française', () => {
    const s = synth([voice('fr-FR')]);
    expect(speak('Casa', s)).toBe('pas_de_voix');
    expect(s.speak).not.toHaveBeenCalled();
    expect(speechNotice.text).toContain('Roumain');
  });

  it('essaie quand même si la liste des voix est vide (certains Android)', () => {
    const s = synth([]);
    expect(speak('Casa', s)).toBe('ok');
    expect((s.speak.mock.calls[0][0] as FakeUtterance).lang).toBe('ro-RO');
  });

  it('lit dans la langue du cours ouvert', () => {
    setCourse({ language: 'es', source_language: 'fr', name: 'Espagnol', speech_lang: 'es-ES' });
    const s = synth([voice('ro-RO'), voice('es-MX'), voice('es-ES')]);
    expect(speak('Hola', s)).toBe('ok');
    const u = s.speak.mock.calls[0][0] as FakeUtterance;
    expect(u.lang).toBe('es-ES');
    expect((u.voice as SpeechSynthesisVoice).lang).toBe('es-ES');
  });

  it('non disponible sans synthèse vocale', () => {
    expect(speak('Casa', undefined)).toBe('non_disponible');
  });
});

describe('lecture automatique', () => {
  it("ne répète pas l'avis de voix absente à chaque exercice", async () => {
    vi.resetModules(); // module neuf : l'avis n'a encore jamais été montré
    const { speak, speechNotice } = await import('../src/lib/speech.svelte');
    const s = synth([voice('fr-FR')]);
    speak('Casa', s, { auto: true });
    expect(speechNotice.text).toContain('Roumain');
    speechNotice.text = '';
    speak('Casa', s, { auto: true });
    expect(speechNotice.text).toBe('');
  });
});

describe('voix muette', () => {
  const said = (s: ReturnType<typeof synth>, i = 0) => s.speak.mock.calls[i][0] as FakeUtterance;

  it("prévient si rien ne sort : voix annoncée par le téléphone mais pas installée", () => {
    speak('Casa', synth([voice('ro-RO')]));
    expect(speechNotice.text).toBe('');
    vi.advanceTimersByTime(START_TIMEOUT_MS);
    expect(device.mute).toBe(true);
    expect(speechNotice.text).toContain('Installer des données vocales');
  });

  it('ne dit rien quand la voix commence', () => {
    const s = synth([voice('ro-RO')]);
    speak('Casa', s);
    said(s).onstart!();
    vi.advanceTimersByTime(START_TIMEOUT_MS * 2);
    expect(device.mute).toBe(false);
    expect(speechNotice.text).toBe('');
  });

  it('une lecture coupée par la suivante n’est pas une panne, une erreur de synthèse si', () => {
    const s = synth([voice('ro-RO')]);
    speak('Casa', s);
    speak('Masa', s);
    said(s, 0).onerror!({ error: 'interrupted' });
    expect(device.mute).toBe(false);
    said(s, 1).onerror!({ error: 'language-unavailable' });
    expect(device.mute).toBe(true);
  });

  it('« Je n’entends rien » montre la lecture ; « Réessayer » revient au son', () => {
    vi.stubGlobal('speechSynthesis', synth([voice('ro-RO')]));
    expect(canHear('Casa')).toBe(true);
    reportNoSound();
    expect(settings.readInstead).toBe(true);
    expect(canHear('Casa')).toBe(false);
    expect(speechNotice.text).not.toBe('');
    retrySound();
    expect(canHear('Casa')).toBe(true);
  });

  it('sans synthèse vocale (fenêtre intégrée à une autre appli), conseille Chrome', () => {
    expect(canHear('Casa')).toBe(false);
    reportNoSound();
    expect(speechNotice.text).toContain('Chrome');
  });
});

describe('enregistrements livrés avec l’appli', () => {
  class FakeAudio {
    static last: FakeAudio;
    static fail: string | null = null;
    src = '';
    pause = vi.fn();
    play = vi.fn(() => (FakeAudio.fail ? Promise.reject({ name: FakeAudio.fail }) : Promise.resolve()));
    constructor() {
      FakeAudio.last = this;
    }
  }

  it('une même clé pour « Мама је ту. » et « мама је ту »', () => {
    expect(soundKey('Мама  је ту.')).toBe('мама је ту');
    expect(soundKey('Ко је то?')).toBe('ко је то?');
  });

  /** Le paquet de la leçon : trois octets pour « мама », deux pour « тата ». */
  const FILES = { мама: ['R01.mp3', 0, 3], тата: ['R01.mp3', 3, 2] };
  const pack = vi.fn(async () => ({ ok: true, arrayBuffer: async () => new Uint8Array([1, 2, 3, 4, 5]).buffer }));
  /** Module neuf (paquets et lecteur vides), avec un lecteur audio qui échoue au besoin. */
  async function fresh(fail: string | null, getPack: unknown = pack) {
    vi.resetModules();
    FakeAudio.fail = fail;
    const blobs: Blob[] = [];
    vi.stubGlobal('Audio', FakeAudio);
    vi.stubGlobal('fetch', getPack);
    vi.spyOn(URL, 'createObjectURL').mockImplementation((b) => `blob:${blobs.push(b as Blob)}`);
    const speech = await import('../src/lib/speech.svelte');
    const rec = await import('../src/lib/recordings.svelte');
    await rec.loadRecordings((async () => ({ ok: true, json: async () => FILES })) as unknown as typeof fetch);
    return { ...speech, ...rec, blobs };
  }

  it('lit l’enregistrement, même sur un appareil sans aucune voix', async () => {
    const m = await fresh(null);
    expect(m.canHear('Мама!')).toBe(true);
    expect(m.speak('Мама!', undefined)).toBe('ok');
    await vi.waitFor(() => expect(FakeAudio.last.play).toHaveBeenCalled());
    expect(FakeAudio.last.src).toBe('blob:1');
    expect([...new Uint8Array(await m.blobs[0].arrayBuffer())]).toEqual([1, 2, 3]);
    m.speak('тата', undefined);
    await vi.waitFor(() => expect(m.blobs).toHaveLength(2));
    expect([...new Uint8Array(await m.blobs[1].arrayBuffer())]).toEqual([4, 5]);
    expect(pack).toHaveBeenCalledTimes(1); // le paquet n'est chargé qu'une fois
    expect(m.recordingFor('сестра')).toBeNull();
  });

  it('deux sons demandés de suite : seul le dernier est joué', async () => {
    const m = await fresh(null);
    m.speak('мама', undefined);
    m.speak('тата', undefined);
    await vi.waitFor(() => expect(FakeAudio.last.play).toHaveBeenCalled());
    await vi.advanceTimersByTimeAsync(10);
    expect(FakeAudio.last.play).toHaveBeenCalledTimes(1);
    expect([...new Uint8Array(await m.blobs.at(-1)!.arrayBuffer())]).toEqual([4, 5]);
  });

  it('si le son ne se lit pas, la voix de l’appareil prend le relais', async () => {
    const m = await fresh('NotSupportedError');
    const s = synth([voice('ro-RO')]);
    m.speak('мама', s);
    await vi.waitFor(() => expect(s.speak).toHaveBeenCalled());
  });

  it('paquet introuvable et aucune voix : le dit, et l’exercice montre la lecture', async () => {
    const m = await fresh(null, async () => ({ ok: false, status: 404 }));
    m.speak('мама', undefined);
    await vi.waitFor(() => expect(m.speechNotice.text).not.toBe(''));
    expect(m.canHear('мама')).toBe(false);
  });

  it('lecture automatique refusée par le navigateur : pas une panne, le bouton marche', async () => {
    const m = await fresh('NotAllowedError');
    m.speak('мама', undefined, { auto: true });
    await vi.advanceTimersByTimeAsync(START_TIMEOUT_MS);
    expect(m.speechNotice.text).toBe('');
    expect(m.canHear('мама')).toBe(true);
  });

  it('sans fichier d’enregistrements, rien ne change', async () => {
    await loadRecordings((async () => ({ ok: false })) as unknown as typeof fetch);
    expect(recordingFor('мама')).toBeNull();
  });
});
