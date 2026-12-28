/**
 * Faire entendre la langue apprise : d'abord l'enregistrement livré avec l'appli (recordings.svelte.ts),
 * sinon la synthèse vocale de l'appareil (Web Speech API). Aucun service externe.
 * La langue lue est celle du cours ouvert (course.speech_lang, ex. ro-RO).
 */
import { course, courseNameLower } from './course.svelte';
import { type Clip, forgetRecording, loadRecordings, recordingFor, recordings, soundUrl } from './recordings.svelte';
import { saveSettings, settings } from './settings.svelte';

export type SpeakResult = 'ok' | 'pas_de_voix' | 'non_disponible';

/** Message affiché brièvement par l'appli (voix absente…). */
export const speechNotice = $state({ text: '' });

export function noVoiceHelp(name: string = courseNameLower()): string {
  return `Pas de voix pour le ${name} sur cet appareil. Sur Android : Paramètres › Synthèse vocale › moteur Google › Installer des données vocales › ${name.charAt(0).toUpperCase() + name.slice(1)}.`;
}

export function speechSupported(win: { speechSynthesis?: unknown } = globalThis as never): boolean {
  return typeof win.speechSynthesis !== 'undefined' && typeof SpeechSynthesisUtterance !== 'undefined';
}

/** Retire ce qui ne doit pas être lu : mise en forme, traductions entre parenthèses, flèches. */
export function cleanForSpeech(text: string): string {
  return text
    .replace(/\*\*?/g, '')
    .replace(/\([^)]*\)/g, ' ')
    .replace(/[«»„“”"]/g, ' ')
    .replace(/\s*[→;:]\s*/g, ', ')
    .replace(/\s*\/\s*/g, ', ')
    .replace(/\s+/g, ' ')
    .replace(/^[\s,]+|[\s,]+$/g, '')
    .trim();
}

/** Une voix pour la langue `lang` (ex. ro-RO ou ro) : de préférence locale, qui marche hors ligne. */
export function findVoice(voices: readonly SpeechSynthesisVoice[], lang: string = course.speech_lang): SpeechSynthesisVoice | null {
  const base = lang.toLowerCase().split('-')[0];
  const matching = voices.filter((v) => v.lang.toLowerCase().replace('_', '-').split('-')[0] === base);
  const exact = matching.filter((v) => v.lang.toLowerCase().replace('_', '-') === lang.toLowerCase());
  return exact.find((v) => v.localService) ?? exact[0] ?? matching.find((v) => v.localService) ?? matching[0] ?? null;
}

/** L'appareil a des voix, mais aucune pour la langue du cours (liste vide : pas encore chargée, on ne sait pas). */
export function voiceMissing(synth: Pick<SpeechSynthesis, 'getVoices'> | undefined = globalThis.speechSynthesis): boolean {
  const voices = synth?.getVoices() ?? [];
  return voices.length > 0 && !findVoice(voices);
}

/** Vrai quand la voix de l'appareil a été essayée sans qu'aucun son ne parte. */
export const device = $state({ mute: false });

/** Temps laissé à la voix pour commencer, avant de conclure qu'elle est muette. */
export const START_TIMEOUT_MS = 3000;

/** Ce texte peut-il s'entendre ici ? Un enregistrement suffit ; sinon il faut une voix qui marche. */
export function canHear(text: string): boolean {
  if (settings.readInstead) return false;
  return recordingFor(text) !== null || (speechSupported() && !device.mute && !voiceMissing());
}

export function noSoundHelp(): string {
  if (Object.keys(recordings.files).length > 0) {
    return 'Monte le volume « multimédia » du téléphone (pas celui de la sonnerie), puis touche « Réessayer le son ».';
  }
  return speechSupported()
    ? noVoiceHelp()
    : "Cette fenêtre ne sait pas lire à voix haute. Ouvre l'appli dans Chrome pour entendre les mots.";
}

let noticeShown = false;

function warn(auto: boolean) {
  if (!auto || !noticeShown) speechNotice.text = noVoiceHelp();
  noticeShown = true;
}

let player: HTMLAudioElement | undefined;
/** Numéro de la dernière lecture demandée : une seule à la fois. */
let request = 0;

/**
 * Fait entendre `text` : l'enregistrement livré avec l'appli s'il existe, sinon la voix de l'appareil.
 * Avec `auto` (lecture automatique), un avertissement ne s'affiche qu'une fois.
 * `onEnd` est appelé quand le son est allé au bout (pas s'il est interrompu) : on peut enchaîner les phrases.
 */
export function speak(
  text: string,
  synth: SpeechSynthesis | undefined = globalThis.speechSynthesis,
  { auto = false, onEnd }: { auto?: boolean; onEnd?: () => void } = {},
): SpeakResult {
  const clip = recordingFor(cleanForSpeech(text));
  request += 1;
  if (clip && typeof Audio !== 'undefined') {
    synth?.cancel();
    void playClip(clip, text, synth, auto, request, onEnd);
    return 'ok';
  }
  player?.pause();
  return speakWithDevice(text, synth, auto, onEnd);
}

/** Arrête le son en cours (on quitte l'écran, ou on touche « Arrêter »). */
export function stopSpeaking(synth: SpeechSynthesis | undefined = globalThis.speechSynthesis) {
  request += 1;
  player?.pause();
  synth?.cancel();
}

async function playClip(
  clip: Clip,
  text: string,
  synth: SpeechSynthesis | undefined,
  auto: boolean,
  mine: number,
  onEnd?: () => void,
) {
  player ??= new Audio();
  player.pause();
  player.onended = () => {
    if (mine === request) onEnd?.();
  };
  try {
    const url = await soundUrl(clip);
    if (mine !== request) return; // un autre son a été demandé pendant le chargement
    player.src = url;
    await player.play();
  } catch (e) {
    // NotAllowedError : lecture automatique refusée ; AbortError : un autre son a pris la place. Le bouton marche.
    const name = (e as { name?: string })?.name;
    if (name === 'NotAllowedError' || name === 'AbortError' || mine !== request) return;
    // Son illisible ou pas encore téléchargé : la voix de l'appareil, sinon la lecture en lettres latines.
    forgetRecording(cleanForSpeech(text));
    if (speakWithDevice(text, synth, auto, onEnd) === 'non_disponible') speechNotice.text = noSoundHelp();
  }
}

function speakWithDevice(text: string, synth: SpeechSynthesis | undefined, auto: boolean, onEnd?: () => void): SpeakResult {
  if (!synth || typeof SpeechSynthesisUtterance === 'undefined') return 'non_disponible';
  const spoken = cleanForSpeech(text);
  if (!spoken) return 'ok';
  const voices = synth.getVoices();
  const voice = findVoice(voices);
  // Liste de voix connue mais sans la langue du cours : mieux vaut prévenir que lire avec une voix française.
  if (voices.length > 0 && !voice) {
    device.mute = true;
    warn(auto);
    return 'pas_de_voix';
  }
  const u = new SpeechSynthesisUtterance(spoken);
  u.lang = course.speech_lang;
  if (voice) {
    try {
      u.voice = voice;
    } catch {
      // voix refusée par le navigateur : la langue (ex. ro-RO) suffit à choisir une voix
    }
  }
  u.rate = 0.85; // un peu plus lent, pour des apprenants
  watch(u, auto, onEnd);
  synth.cancel();
  synth.speak(u);
  return 'ok';
}

let timer: ReturnType<typeof setTimeout> | undefined;

/** Une voix peut être annoncée par l'appareil sans être installée : rien ne sort, et rien ne le dit. On le repère. */
function watch(u: SpeechSynthesisUtterance, auto: boolean, onEnd?: () => void) {
  const mine = request;
  const silent = () => {
    device.mute = true;
    warn(auto);
  };
  clearTimeout(timer); // une seule lecture à la fois : la précédente est annulée
  timer = setTimeout(silent, START_TIMEOUT_MS);
  u.onstart = () => {
    clearTimeout(timer);
    device.mute = false;
  };
  u.onend = () => {
    clearTimeout(timer);
    if (mine === request) onEnd?.();
  };
  u.onerror = (e) => {
    clearTimeout(timer);
    // interrompue par une autre lecture, ou lecture automatique refusée : ce n'est pas une panne
    if (!['interrupted', 'canceled', 'not-allowed'].includes(e.error)) silent();
  };
}

/** « Je n'entends rien » : on passe à la lecture en lettres latines, et on dit quoi faire. */
export function reportNoSound() {
  settings.readInstead = true;
  saveSettings();
  speechNotice.text = noSoundHelp();
}

/** Réessayer le son après une panne ou un « Je n'entends rien ». */
export function retrySound() {
  settings.readInstead = false;
  saveSettings();
  device.mute = false;
  speechNotice.text = '';
  void loadRecordings(); // si un fichier n'avait pas pu être lu
}

// Certains navigateurs chargent la liste des voix plus tard.
if (typeof globalThis.speechSynthesis !== 'undefined') {
  globalThis.speechSynthesis.getVoices();
}
