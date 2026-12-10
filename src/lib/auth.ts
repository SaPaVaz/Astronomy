import crypto from "node:crypto";
import fsp from "node:fs/promises";
import { createMutex, getAccountsPath, jsonResponse, writeJsonAtomic } from "./storage";

export const SESSION_COOKIE_NAME = "cosmic_session";
export const SESSION_MAX_AGE = 30 * 24 * 60 * 60;
export const PASSWORD_HASH_ITERATIONS = 310_000;

export interface AccountUser {
  username?: string;
  email?: string;
  name: string;
  password_salt?: string;
  password_hash?: string;
  photo?: string | null;
}

export interface SessionRecord {
  user_id: string;
  expires_at: number;
}

export interface AccountStore {
  users: Record<string, AccountUser>;
  sessions: Record<string, SessionRecord>;
}

export const withAccountLock = createMutex();

export function isValidHexId(value: unknown): value is string {
  return typeof value === "string" && /^[a-f0-9]{32}$/.test(value);
}

export async function readAccountStore(): Promise<AccountStore> {
  try {
    const raw = await fsp.readFile(getAccountsPath(), "utf-8");
    const store = JSON.parse(raw) as unknown;
    if (
      !store ||
      typeof store !== "object" ||
      Array.isArray(store) ||
      typeof (store as AccountStore).users !== "object" ||
      (store as AccountStore).users === null ||
      Array.isArray((store as AccountStore).users) ||
      typeof (store as AccountStore).sessions !== "object" ||
      (store as AccountStore).sessions === null ||
      Array.isArray((store as AccountStore).sessions)
    ) {
      throw new Error("Format data akun tidak valid.");
    }
    return store as AccountStore;
  } catch (error) {
    const code = (error as NodeJS.ErrnoException)?.code;
    if (code === "ENOENT") {
      return { users: {}, sessions: {} };
    }
    if (error instanceof Error && error.message === "Format data akun tidak valid.") {
      throw error;
    }
    throw new Error(`Data akun tidak dapat dibaca: ${error instanceof Error ? error.message : String(error)}`);
  }
}

export async function writeAccountStore(store: AccountStore): Promise<void> {
  await writeJsonAtomic(getAccountsPath(), store);
}

export function normalizeUsername(value: unknown): string {
  if (typeof value !== "string") {
    throw new Error("Nama pengguna tidak valid.");
  }
  const username = value.trim();
  const emailPattern =
    /^[A-Za-z0-9_%+-]+(?:\.[A-Za-z0-9_%+-]+)*@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$/;
  if (username.length <= 254 && emailPattern.test(username)) {
    return username.toLowerCase();
  }
  if (!/^[A-Za-z0-9._-]{3,32}$/.test(username)) {
    throw new Error("Gunakan nama pengguna 3–32 karakter atau alamat email yang valid.");
  }
  return username.toLowerCase();
}

export function validatePassword(value: unknown): string {
  if (typeof value !== "string" || value.length < 8 || value.length > 128) {
    throw new Error("Kata sandi harus berisi 8–128 karakter.");
  }
  return value;
}

export function validateDisplayName(value: unknown): string {
  if (typeof value !== "string") {
    throw new Error("Nama tampilan tidak valid.");
  }
  const name = value.trim();
  if (name.length < 1 || name.length > 32 || [...name].some((ch) => ch.charCodeAt(0) < 32)) {
    throw new Error("Nama tampilan harus berisi 1 sampai 32 karakter.");
  }
  return name;
}

export function hashPassword(password: string, salt: Buffer): Buffer {
  return crypto.pbkdf2Sync(password, salt, PASSWORD_HASH_ITERATIONS, 32, "sha256");
}

function isSecureRequest(request: Request): boolean {
  const forwardedProto = request.headers.get("x-forwarded-proto");
  if (forwardedProto) {
    return forwardedProto.split(",")[0].trim().toLowerCase() === "https";
  }
  try {
    return new URL(request.url).protocol === "https:";
  } catch {
    return false;
  }
}

export function issueSessionCookie(store: AccountStore, userId: string, request: Request): string {
  const sessionToken = crypto.randomBytes(32).toString("base64url");
  const sessionKey = crypto.createHash("sha256").update(sessionToken, "utf-8").digest("hex");
  store.sessions[sessionKey] = {
    user_id: userId,
    expires_at: Math.floor(Date.now() / 1000) + SESSION_MAX_AGE,
  };
  const secureFlag = isSecureRequest(request) ? "; Secure" : "";
  return `${SESSION_COOKIE_NAME}=${sessionToken}; HttpOnly; SameSite=Lax; Path=/; Max-Age=${SESSION_MAX_AGE}${secureFlag}`;
}

export function clearSessionCookie(request: Request): string {
  const secureFlag = isSecureRequest(request) ? "; Secure" : "";
  return `${SESSION_COOKIE_NAME}=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0${secureFlag}`;
}

export function getSessionToken(request: Request): string | null {
  const cookieHeader = request.headers.get("cookie");
  if (!cookieHeader) return null;
  for (const part of cookieHeader.split(";")) {
    const index = part.indexOf("=");
    if (index === -1) continue;
    const key = part.slice(0, index).trim();
    if (key === SESSION_COOKIE_NAME) {
      const value = part.slice(index + 1).trim();
      return value || null;
    }
  }
  return null;
}

export function isSameOrigin(request: Request): boolean {
  const origin = request.headers.get("origin");
  if (!origin) return true;
  let parsed: URL;
  try {
    parsed = new URL(origin);
  } catch {
    return false;
  }
  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    return false;
  }
  const forwardedHost = request.headers.get("x-forwarded-host")?.split(",")[0]?.trim().toLowerCase();
  const host = request.headers.get("host")?.trim().toLowerCase();
  let urlHost = "";
  try {
    urlHost = new URL(request.url).host.toLowerCase();
  } catch {
    urlHost = "";
  }
  const originHost = parsed.host.toLowerCase();
  return originHost === forwardedHost || originHost === host || originHost === urlHost;
}

export async function readJsonBody(
  request: Request,
  maximumSize: number
): Promise<{ body: Record<string, unknown> } | { errorResponse: Response }> {
  const contentType = (request.headers.get("content-type") || "").split(";", 1)[0].trim().toLowerCase();
  if (contentType !== "application/json") {
    return { errorResponse: jsonResponse(415, { error: "Content-Type harus application/json." }) };
  }
  let rawBytes: Uint8Array;
  try {
    rawBytes = new Uint8Array(await request.arrayBuffer());
  } catch {
    return { errorResponse: jsonResponse(400, { error: "Permintaan tidak dapat dibaca." }) };
  }
  if (rawBytes.byteLength <= 0 || rawBytes.byteLength > maximumSize) {
    return { errorResponse: jsonResponse(413, { error: "Ukuran permintaan tidak valid." }) };
  }
  let parsed: unknown;
  try {
    const text = new TextDecoder("utf-8", { fatal: true }).decode(rawBytes);
    parsed = JSON.parse(text);
  } catch (error) {
    return {
      errorResponse: jsonResponse(400, {
        error: `JSON tidak valid: ${error instanceof Error ? error.message : String(error)}`,
      }),
    };
  }
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    return { errorResponse: jsonResponse(400, { error: "Permintaan harus berupa objek JSON." }) };
  }
  return { body: parsed as Record<string, unknown> };
}

export async function getAuthenticatedUser(
  request: Request
): Promise<{ userId: string; user: AccountUser & { username: string; name: string } } | null> {
  const token = getSessionToken(request);
  if (!token) return null;
  const sessionKey = crypto.createHash("sha256").update(token, "utf-8").digest("hex");
  return withAccountLock(async () => {
    const store = await readAccountStore();
    const session = store.sessions[sessionKey];
    if (
      !session ||
      typeof session !== "object" ||
      typeof session.expires_at !== "number" ||
      !Number.isInteger(session.expires_at) ||
      session.expires_at <= Math.floor(Date.now() / 1000)
    ) {
      return null;
    }
    const userId = session.user_id;
    const user = typeof userId === "string" ? store.users[userId] : undefined;
    if (
      !isValidHexId(userId) ||
      !user ||
      typeof user !== "object" ||
      typeof user.username !== "string" ||
      typeof user.name !== "string"
    ) {
      return null;
    }
    return { userId, user: user as AccountUser & { username: string; name: string } };
  });
}
