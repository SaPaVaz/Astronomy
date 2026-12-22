import net from "node:net";
import tls from "node:tls";

type RestKvConfig = {
  kind: "rest";
  url: string;
  token: string;
  source: string;
};

type TcpRedisConfig = {
  kind: "redis";
  url: string;
  source: string;
};

type CloudKvConfig = RestKvConfig | TcpRedisConfig;

function getKvConfig(): CloudKvConfig | null {
  const directRestPairs: Array<[string, string]> = [
    ["KV_REST_API_URL", "KV_REST_API_TOKEN"],
    ["UPSTASH_REDIS_REST_URL", "UPSTASH_REDIS_REST_TOKEN"],
  ];

  for (const [urlKey, tokenKey] of directRestPairs) {
    const url = (process.env[urlKey] || "").trim();
    const token = (process.env[tokenKey] || "").trim();
    if (url && token) {
      return { kind: "rest", url: url.replace(/\/+$/, ""), token, source: urlKey };
    }
  }

  // Also detect custom-prefixed Vercel Storage REST env vars (e.g. ASTRONOMY_KV_REST_API_URL / *_UPSTASH_REDIS_REST_URL)
  for (const [key, rawVal] of Object.entries(process.env)) {
    const url = (rawVal || "").trim();
    if (!url || !/^https?:\/\//i.test(url)) continue;
    if (key.endsWith("_KV_REST_API_URL")) {
      const prefix = key.slice(0, -"_KV_REST_API_URL".length);
      const token = (process.env[`${prefix}_KV_REST_API_TOKEN`] || "").trim();
      if (token) return { kind: "rest", url: url.replace(/\/+$/, ""), token, source: key };
    }
    if (key.endsWith("_UPSTASH_REDIS_REST_URL")) {
      const prefix = key.slice(0, -"_UPSTASH_REDIS_REST_URL".length);
      const token = (process.env[`${prefix}_UPSTASH_REDIS_REST_TOKEN`] || "").trim();
      if (token) return { kind: "rest", url: url.replace(/\/+$/, ""), token, source: key };
    }
  }

  // Also detect standard Redis TCP/TLS URLs (Vercel Marketplace -> Redis / Redis Cloud / Upstash TCP)
  const directRedisKeys = ["REDIS_URL", "REDIS_TLS_URL", "KV_URL", "UPSTASH_REDIS_URL"];
  for (const key of directRedisKeys) {
    const url = (process.env[key] || "").trim();
    if (/^rediss?:\/\//i.test(url)) {
      return { kind: "redis", url, source: key };
    }
  }
  for (const [key, rawVal] of Object.entries(process.env)) {
    const url = (rawVal || "").trim();
    if (!url || !/^rediss?:\/\//i.test(url)) continue;
    if (key.endsWith("_REDIS_URL") || key.endsWith("_KV_URL")) {
      return { kind: "redis", url, source: key };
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

function encodeRespCommand(args: string[]): Buffer {
  const parts: Buffer[] = [Buffer.from(`*${args.length}\r\n`, "utf8")];
  for (const arg of args) {
    const buf = Buffer.from(arg, "utf8");
    parts.push(Buffer.from(`$${buf.length}\r\n`, "utf8"), buf, Buffer.from("\r\n", "utf8"));
  }
  return Buffer.concat(parts);
}

type ParsedResp =
  | { kind: "ok"; value: string | number | null; nextPos: number }
  | { kind: "error"; message: string; nextPos: number };

function tryParseResp(buf: Buffer, pos: number): ParsedResp | null {
  if (pos >= buf.length) return null;
  const crlf = buf.indexOf("\r\n", pos);
  if (crlf === -1) return null;
  const type = buf[pos];
  const line = buf.subarray(pos + 1, crlf).toString("utf8");

  if (type === 43) {
    // '+' Simple String
    return { kind: "ok", value: line, nextPos: crlf + 2 };
  }
  if (type === 45) {
    // '-' Error
    return { kind: "error", message: line, nextPos: crlf + 2 };
  }
  if (type === 58) {
    // ':' Integer
    return { kind: "ok", value: Number(line), nextPos: crlf + 2 };
  }
  if (type === 36) {
    // '$' Bulk String
    const len = Number(line);
    if (!Number.isInteger(len)) {
      return { kind: "error", message: "Invalid RESP bulk length", nextPos: crlf + 2 };
    }
    if (len < 0) {
      return { kind: "ok", value: null, nextPos: crlf + 2 };
    }
    const end = crlf + 2 + len;
    if (buf.length < end + 2) return null;
    const value = buf.subarray(crlf + 2, end).toString("utf8");
    return { kind: "ok", value, nextPos: end + 2 };
  }
  return { kind: "error", message: `Unsupported RESP type byte ${type}`, nextPos: crlf + 2 };
}

async function redisTcpCommand<T = unknown>(redisUrl: string, command: Array<string>): Promise<T | null> {
  const parsed = new URL(redisUrl);
  const useTls = parsed.protocol === "rediss:";
  const host = parsed.hostname;
  const port = parsed.port ? Number(parsed.port) : 6379;
  const username = parsed.username ? decodeURIComponent(parsed.username) : "";
  const password = parsed.password ? decodeURIComponent(parsed.password) : "";
  const dbMatch = parsed.pathname ? /^\/(\d+)$/.exec(parsed.pathname) : null;
  const dbIndex = dbMatch ? Number(dbMatch[1]) : 0;

  const pipeline: string[][] = [];
  if (password) {
    if (username && username !== "default") {
      pipeline.push(["AUTH", username, password]);
    } else {
      pipeline.push(["AUTH", password]);
    }
  }
  if (dbIndex > 0) {
    pipeline.push(["SELECT", String(dbIndex)]);
  }
  pipeline.push(command);

  const payload = Buffer.concat(pipeline.map(encodeRespCommand));
  const expectedReplies = pipeline.length;

  return new Promise<T | null>((resolve, reject) => {
    let settled = false;
    let buffer: Buffer = Buffer.alloc(0);
    const replies: Array<string | number | null> = [];

    const finish = (err: Error | null, result?: T | null) => {
      if (settled) return;
      settled = true;
      try {
        socket.destroy();
      } catch {}
      if (err) reject(err);
      else resolve((result ?? null) as T | null);
    };

    const socket = useTls
      ? tls.connect({ host, port, servername: host, timeout: 5000 })
      : net.connect({ host, port, timeout: 5000 });

    socket.setTimeout(5000);
    socket.once("timeout", () => finish(new Error("Redis connection timed out")));
    socket.once("error", (err) => finish(err instanceof Error ? err : new Error(String(err))));

    const onConnect = () => {
      socket.write(payload);
    };
    if (useTls) {
      socket.once("secureConnect", onConnect);
    } else {
      socket.once("connect", onConnect);
    }

    socket.on("data", (chunk: Buffer) => {
      buffer = buffer.length ? Buffer.concat([buffer, chunk]) : chunk;
      let pos = 0;
      while (replies.length < expectedReplies) {
        const res = tryParseResp(buffer, pos);
        if (!res) break;
        pos = res.nextPos;
        if (res.kind === "error") {
          finish(new Error(`Redis error: ${res.message}`));
          return;
        }
        replies.push(res.value);
      }
      if (pos > 0) {
        buffer = buffer.subarray(pos);
      }
      if (replies.length >= expectedReplies) {
        finish(null, replies[expectedReplies - 1] as T | null);
      }
    });

    socket.once("close", () => {
      if (!settled) {
        finish(new Error("Redis connection closed before reply"));
      }
    });
  });
}

async function kvCommand<T = unknown>(command: Array<string>): Promise<T | null> {
  const cfg = getKvConfig();
  if (!cfg) return null;
  if (cfg.kind === "redis") {
    return redisTcpCommand<T>(cfg.url, command);
  }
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
