function getKvConfig(): { url: string; token: string } | null {
  const url = (process.env.KV_REST_API_URL || process.env.UPSTASH_REDIS_REST_URL || "").trim();
  const token = (process.env.KV_REST_API_TOKEN || process.env.UPSTASH_REDIS_REST_TOKEN || "").trim();
  if (!url || !token) return null;
  return { url: url.replace(/\/+$/, ""), token };
}

export function isCloudKvEnabled(): boolean {
  return getKvConfig() !== null;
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
