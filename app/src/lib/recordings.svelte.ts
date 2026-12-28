/**
 * Enregistrements livrés avec l'appli (public/audio/) : ils s'entendent sur tout appareil, même sans voix serbe.
 * `index.json` associe un texte (voir soundKey) à son fichier. Sans enregistrement, la voix de l'appareil prend le relais.
 */
export const recordings = $state<{ files: Record<string, string> }>({ files: {} });

/** Clé d'un texte : minuscules, sans ponctuation finale. La même règle est dans pipeline/audio.py. */
export function soundKey(text: string): string {
  return text.normalize('NFC').toLowerCase().replace(/\s+/g, ' ').replace(/[\s.!…]+$/, '').trim();
}

export function recordingFor(text: string): string | null {
  const file = recordings.files[soundKey(text)];
  return file ? `${import.meta.env.BASE_URL}audio/${file}` : null;
}

export async function loadRecordings(get: typeof fetch = fetch): Promise<void> {
  try {
    const r = await get(`${import.meta.env.BASE_URL}audio/index.json`);
    if (r.ok) recordings.files = (await r.json()) as Record<string, string>;
  } catch {
    // pas d'enregistrements : on garde la voix de l'appareil
  }
}
