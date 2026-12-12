function getKvConfig(): { url: string; token: string; source: string } | null {
  const directPairs: Array<[string, string]> = [
    ["KV_REST_API_URL", "KV_REST_API_TOKEN"],
    ["UPSTASH_REDIS_REST_URL", "UPSTASH_REDIS_REST_TOKEN"],
  ];

  for (const [urlKey, tokenKey] of directPairs) {
    const url = (process.env[urlKey] || "").trim();
    const token = (process.env[tokenKey] || "").trim();
    if (url && token) {
      return { url: url.replace(/\/+$/, ""), token, source: urlKey };
    }
  }

  // Also detect custom-prefixed Vercel Storage env vars (e.g. ASTRONOMY_KV_REST_API_URL / *_UPSTASH_REDIS_REST_URL)
  for (const [key, rawVal] of Object.entries(process.env)) {
    const url = (rawVal || "").trim();
    if (!url || !/^https?:\/\//i.test(url)) continue;
    if (key.endsWith("_KV_REST_API_URL")) {
      const prefix = key.slice(0, -"_KV_REST_API_URL".length);
      const token = (process.env[`${prefix}_KV_REST_API_TOKEN`] || "").trim();
      if (token) return { url: url.replace(/\/+$/, ""), token, source: key };
    }
    if (key.endsWith("_UPSTASH_REDIS_REST_URL")) {
      const prefix = key.slice(0, -"_UPSTASH_REDIS_REST_URL".length);
      const token = (process.env[`${prefix}_UPSTASH_REDIS_REST_TOKEN`] || "").trim();
      if (token) return { url: url.replace(/\/+$/, ""), token, source: key };
    }
  }

  return null;
}

export function isCloudKvEnabled(): boolean {
  return getKvConfig() !== null;
}

export function getCloudKvStatus(): { enabled: boolean; source: string | null } {
  const cfg = getKvConfig();
  return { enabled: Boolean(cfg), source: cfg ? cfg.source : null };
}

async function kvCommand<T = unknown>(command: Array<string>): Promise<T | null> {
  const cfg = getKvConfig();
  if (!cfg) return null;
  const response = await fetch(cfg.url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${cfg.token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(command),
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`Cloud KV HTTP ${response.status}`);
  }
  const data = (await response.json()) as { result?: T; error?: string };
  if (data.error) {
    throw new Error(data.error);
  }
  return (data.result ?? null) as T | null;
}

export async function kvGetJson<T>(key: string): Promise<T | null> {
  const raw = await kvCommand<string | null>(["GET", key]);
  if (typeof raw !== "string" || !raw) return null;
  try {
    return JSON.parse(raw) as T;
  } catch {
    return null;
  }
}

export async function kvSetJson(key: string, value: unknown): Promise<boolean> {
  if (!isCloudKvEnabled()) return false;
  await kvCommand(["SET", key, JSON.stringify(value)]);
  return true;
}

export async function kvGetString(key: string): Promise<string | null> {
  const raw = await kvCommand<string | null>(["GET", key]);
  return typeof raw === "string" ? raw : null;
}

export async function kvSetString(key: string, value: string): Promise<boolean> {
  if (!isCloudKvEnabled()) return false;
  await kvCommand(["SET", key, value]);
  return true;
}

export async function kvDelete(key: string): Promise<boolean> {
  if (!isCloudKvEnabled()) return false;
  await kvCommand(["DEL", key]);
  return true;
}
