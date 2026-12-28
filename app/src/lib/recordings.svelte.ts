/**
 * Enregistrements livrés avec l'appli (public/audio/) : ils s'entendent sur tout appareil, même sans voix serbe.
 * Un paquet par leçon (R07.mp3 : ses MP3 à la suite), chargé à l'ouverture de la leçon ou à la première écoute.
 * `index.json` : texte (voir soundKey) → [paquet, début, longueur]. Sans enregistrement, la voix de l'appareil prend le relais.
 */
export type Clip = [pack: string, start: number, length: number];
export const recordings = $state<{ files: Record<string, Clip> }>({ files: {} });

/** Clé d'un texte : minuscules, sans ponctuation finale. La même règle est dans pipeline/audio.py. */
export function soundKey(text: string): string {
  return text.normalize('NFC').toLowerCase().replace(/\s+/g, ' ').replace(/[\s.!…]+$/, '').trim();
}

export function recordingFor(text: string): Clip | null {
  return recordings.files[soundKey(text)] ?? null;
}

const packs = new Map<string, Promise<ArrayBuffer>>();
const urls = new Map<string, string>();

function loadPack(name: string): Promise<ArrayBuffer> {
  let pack = packs.get(name);
  if (!pack) {
    pack = fetch(`${import.meta.env.BASE_URL}audio/${name}`).then((r) => {
      if (!r.ok) throw new Error(`${name} : ${r.status}`);
      return r.arrayBuffer();
    });
    pack.catch(() => packs.delete(name)); // on pourra réessayer
    packs.set(name, pack);
  }
  return pack;
}

/** Charge d'avance le paquet d'un texte, pour que le son parte tout de suite. */
export function preloadSound(text: string): void {
  const clip = recordingFor(text);
  if (clip) loadPack(clip[0]).catch(() => {});
}

/** Adresse du son d'un texte, prête pour un lecteur audio. */
export async function soundUrl(clip: Clip): Promise<string> {
  const [name, start, length] = clip;
  const id = `${name}#${start}+${length}`;
  let url = urls.get(id);
  if (!url) {
    const data = (await loadPack(name)).slice(start, start + length);
    if (data.byteLength !== length) throw new Error(`${id} : paquet incomplet`);
    url = URL.createObjectURL(new Blob([data], { type: 'audio/mpeg' }));
    urls.set(id, url);
  }
  return url;
}

/** Un son n'a pas pu être lu : on ne compte plus sur lui jusqu'au prochain chargement. */
export function forgetRecording(text: string) {
  const { [soundKey(text)]: _, ...rest } = recordings.files;
  recordings.files = rest;
}

export async function loadRecordings(get: typeof fetch = fetch): Promise<void> {
  try {
    const r = await get(`${import.meta.env.BASE_URL}audio/index.json`);
    if (r.ok) recordings.files = (await r.json()) as Record<string, Clip>;
  } catch {
    // pas d'enregistrements : on garde la voix de l'appareil
  }
}
