/** Réglages de l'appareil (pas de la progression) : gardés dans localStorage. */

const KEY = 'azbuka-reglages';

interface Settings {
  /** Lire la phrase correcte (langue apprise) après chaque exercice. */
  autoSpeak: boolean;
  /** « Je n'entends rien » : montrer la lecture en lettres latines à la place du son. */
  readInstead: boolean;
}

function load(): Settings {
  const defaults: Settings = { autoSpeak: true, readInstead: false };
  try {
    return { ...defaults, ...JSON.parse(globalThis.localStorage?.getItem(KEY) ?? '{}') };
  } catch {
    return defaults;
  }
}

export const settings = $state<Settings>(load());

export function saveSettings() {
  try {
    globalThis.localStorage?.setItem(KEY, JSON.stringify(settings));
  } catch {
    // stockage indisponible : le réglage vaut pour cette visite seulement
  }
}
