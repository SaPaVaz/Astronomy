import { isSameOrigin, readJsonBody } from "@/lib/auth";
import { jsonResponse } from "@/lib/storage";

const MAX_BATCH_ITEMS = 40;
const MAX_ITEM_LENGTH = 1400;
const MAX_CACHE_ENTRIES = 6000;
const serverCache = new Map<string, string>();

function setCache(key: string, value: string): void {
  if (serverCache.size >= MAX_CACHE_ENTRIES) {
    const oldestKey = serverCache.keys().next().value;
    if (typeof oldestKey === "string") {
      serverCache.delete(oldestKey);
    }
  }
  serverCache.set(key, value);
}

async function fetchGoogleTranslate(text: string): Promise<string> {
  const url =
    "https://translate.googleapis.com/translate_a/single?client=gtx&sl=id&tl=en&dt=t&q=" +
    encodeURIComponent(text);
  const res = await fetch(url, {
    method: "GET",
    headers: {
      "User-Agent": "Mozilla/5.0",
      Accept: "application/json",
    },
    signal: AbortSignal.timeout(8000),
  });
  if (!res.ok) {
    throw new Error(`Translate upstream HTTP ${res.status}`);
  }
  const data = (await res.json()) as unknown;
  if (!Array.isArray(data) || !Array.isArray(data[0])) {
    throw new Error("Format respons terjemahan tidak valid.");
  }
  const segments = data[0] as Array<unknown>;
  return segments
    .map((part) => (Array.isArray(part) && typeof part[0] === "string" ? part[0] : ""))
    .join("");
}

async function translateBatch(items: string[]): Promise<Map<string, string>> {
  const out = new Map<string, string>();
  if (!items.length) return out;

  const SEP_TOKEN = "[[[ASTRO_SEP_918273]]]";
  const SEP_REGEX = /\s*\[\[\[\s*ASTRO_SEP_918273\s*\]\]\]\s*/g;

  // Split into character-bounded chunks (~3200 chars each) so GET URL stays well within limits
  const chunks: string[][] = [];
  let current: string[] = [];
  let currentLen = 0;
  for (const item of items) {
    if (current.length > 0 && (currentLen + item.length + SEP_TOKEN.length + 4 > 2600 || current.length >= 16)) {
      chunks.push(current);
      current = [];
      currentLen = 0;
    }
    current.push(item);
    currentLen += item.length + SEP_TOKEN.length + 4;
  }
  if (current.length > 0) chunks.push(current);

  for (const chunk of chunks) {
    if (chunk.length === 1) {
      try {
        const translated = (await fetchGoogleTranslate(chunk[0])).trim();
        if (translated) {
          out.set(chunk[0], translated);
          setCache(chunk[0], translated);
        }
      } catch {
        // Leave untranslated if upstream fails transiently
      }
      continue;
    }

    try {
      const joined = chunk.join(`\n${SEP_TOKEN}\n`);
      const translatedJoined = await fetchGoogleTranslate(joined);
      const parts = translatedJoined.split(SEP_REGEX);
      if (parts.length === chunk.length) {
        for (let i = 0; i < chunk.length; i++) {
          const val = (parts[i] || "").trim();
          if (val) {
            out.set(chunk[i], val);
            setCache(chunk[i], val);
          }
        }
        continue;
      }
    } catch {
      // Fall through to individual translation fallback
    }

    // Safe fallback: translate small chunk items individually in parallel
    await Promise.all(
      chunk.map(async (item) => {
        try {
          const val = (await fetchGoogleTranslate(item)).trim();
          if (val) {
            out.set(item, val);
            setCache(item, val);
          }
        } catch {
          // Ignore transient single-item error
        }
      })
    );
  }

  return out;
}

export async function POST(request: Request) {
  if (!isSameOrigin(request)) {
    return jsonResponse(403, { error: "Permintaan lintas situs ditolak." });
  }

  const parsed = await readJsonBody(request, 64 * 1024);
  if ("errorResponse" in parsed) {
    return parsed.errorResponse;
  }

  const rawTexts = parsed.body.texts;
  if (!Array.isArray(rawTexts)) {
    return jsonResponse(400, { error: "Parameter texts harus berupa array." });
  }

  const uniqueTexts: string[] = [];
  const seen = new Set<string>();
  for (const entry of rawTexts) {
    if (uniqueTexts.length >= MAX_BATCH_ITEMS) break;
    if (typeof entry !== "string") continue;
    const trimmed = entry.trim();
    if (!trimmed || trimmed.length > MAX_ITEM_LENGTH || seen.has(trimmed)) continue;
    seen.add(trimmed);
    uniqueTexts.push(trimmed);
  }

  const translations: Record<string, string> = {};
  const missing: string[] = [];

  for (const text of uniqueTexts) {
    const cached = serverCache.get(text);
    if (cached) {
      translations[text] = cached;
    } else {
      missing.push(text);
    }
  }

  if (missing.length > 0) {
    const fetched = await translateBatch(missing);
    for (const [k, v] of fetched.entries()) {
      translations[k] = v;
    }
  }

  return jsonResponse(200, { translations });
}
