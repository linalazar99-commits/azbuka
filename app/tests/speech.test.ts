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

  it('lit l’enregistrement, même sur un appareil sans aucune voix', async () => {
    await loadRecordings((async () => ({ ok: true, json: async () => ({ мама: 'a.mp3' }) })) as unknown as typeof fetch);
    vi.stubGlobal('Audio', FakeAudio);
    expect(canHear('Мама!')).toBe(true);
    expect(speak('Мама!', undefined)).toBe('ok');
    expect(FakeAudio.last.src).toContain('audio/a.mp3');
    expect(recordingFor('тата')).toBeNull();
    recordings.files = { мама: 'data:audio/mpeg;base64,AAAA' };
    expect(recordingFor('мама')).toBe('data:audio/mpeg;base64,AAAA');
  });

  it('si le fichier ne se lit pas, la voix de l’appareil prend le relais', async () => {
    recordings.files = { мама: 'a.mp3' };
    vi.stubGlobal('Audio', FakeAudio);
    FakeAudio.last.play.mockImplementation(() => Promise.reject({ name: 'NotSupportedError' }));
    const s = synth([voice('ro-RO')]);
    speak('мама', s);
    await vi.waitFor(() => expect(s.speak).toHaveBeenCalled());
  });

  it('fichier illisible et aucune voix : le dit, et l’exercice montre la lecture', async () => {
    recordings.files = { мама: 'a.mp3', тата: 'b.mp3' };
    vi.stubGlobal('Audio', FakeAudio);
    FakeAudio.last.play.mockImplementation(() => Promise.reject({ name: 'NotSupportedError' }));
    speak('мама', undefined);
    await vi.waitFor(() => expect(speechNotice.text).not.toBe(''));
    expect(canHear('мама')).toBe(false);
    expect(canHear('тата')).toBe(true);
  });

  it('lecture automatique refusée par le navigateur : pas une panne, le bouton marche', async () => {
    recordings.files = { мама: 'a.mp3' };
    vi.stubGlobal('Audio', FakeAudio);
    FakeAudio.last.play.mockImplementation(() => Promise.reject({ name: 'NotAllowedError' }));
    speak('мама', undefined, { auto: true });
    await vi.advanceTimersByTimeAsync(START_TIMEOUT_MS);
    expect(speechNotice.text).toBe('');
    expect(canHear('мама')).toBe(true);
  });

  it('sans fichier d’enregistrements, rien ne change', async () => {
    await loadRecordings((async () => ({ ok: false })) as unknown as typeof fetch);
    expect(recordingFor('мама')).toBeNull();
  });
});
