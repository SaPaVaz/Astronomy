import crypto from "node:crypto";
import fsp from "node:fs/promises";
import { isCloudKvEnabled, kvGetJson, kvSetJson } from "./cloud-kv";
import { createMutex, getAccountsPath, jsonResponse, writeJsonAtomic } from "./storage";

const ACCOUNTS_KV_KEY = "astronomy:accounts:v1";

export const SESSION_COOKIE_NAME = "cosmic_session";
export const SESSION_MAX_AGE = 30 * 24 * 60 * 60;
export const PASSWORD_HASH_ITERATIONS = 310_000;
export const OWNER_ADMIN_EMAIL = "someonehavenewaccoun12344321@gmail.com";

export type UserRole = "admin" | "member";

export interface ModerationStatus {
  type: "kick" | "ban";
  permanent: boolean;
  until: number | null;
  durationLabel?: string;
  reason?: string;
  by?: string;
  createdAt: number;
}

export function isOwnerAccount(username?: string | null, email?: string | null): boolean {
  const u = typeof username === "string" ? username.trim().toLowerCase() : "";
  const e = typeof email === "string" ? email.trim().toLowerCase() : "";
  return u === OWNER_ADMIN_EMAIL || e === OWNER_ADMIN_EMAIL;
}

export function resolveUserRole(
  user?: { username?: string | null; email?: string | null; role?: string | null } | null
): UserRole {
  if (!user) return "member";
  if (isOwnerAccount(user.username, user.email)) return "admin";
  return user.role === "admin" ? "admin" : "member";
}

export function getActiveModeration(user?: AccountUser | null): ModerationStatus | null {
  if (!user || isOwnerAccount(user.username, user.email)) return null;
  const mod = user.moderation;
  if (!mod || typeof mod !== "object") return null;
  if (mod.type !== "kick" && mod.type !== "ban") return null;
  if (mod.permanent === true) {
    return {
      type: "ban",
      permanent: true,
      until: null,
      reason: typeof mod.reason === "string" ? mod.reason : undefined,
      by: typeof mod.by === "string" ? mod.by : undefined,
      createdAt: typeof mod.createdAt === "number" ? mod.createdAt : Date.now(),
    };
  }
  if (typeof mod.until === "number" && Number.isFinite(mod.until) && mod.until > Date.now()) {
    return {
      type: mod.type,
      permanent: false,
      until: Math.floor(mod.until),
      durationLabel: typeof mod.durationLabel === "string" ? mod.durationLabel : undefined,
      reason: typeof mod.reason === "string" ? mod.reason : undefined,
      by: typeof mod.by === "string" ? mod.by : undefined,
      createdAt: typeof mod.createdAt === "number" ? mod.createdAt : Date.now(),
    };
  }
  return null;
}

export function formatDurationRemaining(ms: number): string {
  const totalSec = Math.max(1, Math.ceil(ms / 1000));
  const days = Math.floor(totalSec / 86400);
  const hours = Math.floor((totalSec % 86400) / 3600);
  const minutes = Math.floor((totalSec % 3600) / 60);
  const seconds = totalSec % 60;
  const parts: string[] = [];
  if (days > 0) parts.push(`${days} hari`);
  if (hours > 0) parts.push(`${hours} jam`);
  if (minutes > 0) parts.push(`${minutes} menit`);
  if (seconds > 0 || parts.length === 0) parts.push(`${seconds} detik`);
  return parts.join(" ");
}

export function formatModerationMessage(mod: ModerationStatus): string {
  const reasonSuffix = mod.reason ? ` Alasan: ${mod.reason}.` : "";
  if (mod.type === "kick") {
    const rem = mod.until ? formatDurationRemaining(mod.until - Date.now()) : "2 menit";
    return `Anda di-kick oleh Admin selama 2 menit. Sisa waktu: ${rem}.${reasonSuffix}`;
  }
  if (mod.permanent) {
    return `Anda di-ban oleh Admin selamanya. Anda tidak dapat membuka website ini sampai di-unban oleh Admin.${reasonSuffix}`;
  }
  const rem = mod.until ? formatDurationRemaining(mod.until - Date.now()) : "beberapa saat";
  const dur = mod.durationLabel ? ` selama ${mod.durationLabel}` : "";
  return `Anda di-ban oleh Admin${dur}. Sisa waktu: ${rem}.${reasonSuffix}`;
}

function getSessionSecret(): Buffer {
  const configured =
    process.env.ASTRONOMY_SESSION_SECRET ||
    process.env.SESSION_SECRET ||
    "astronomy-cosmic-quest-session-key-v1";
  return crypto.createHash("sha256").update(configured, "utf-8").digest();
}

export interface SignedSessionPayload {
  uid: string;
  un: string;
  nm: string;
  ph: string | null;
  rl?: UserRole;
  iat?: number;
  exp: number;
}

function signSessionPayload(payload: SignedSessionPayload): string {
  const encoded = Buffer.from(JSON.stringify(payload), "utf-8").toString("base64url");
  const signature = crypto
    .createHmac("sha256", getSessionSecret())
    .update(encoded, "utf-8")
    .digest("base64url");
  return `v1.${encoded}.${signature}`;
}

function verifySignedSession(token: string): SignedSessionPayload | null {
  if (!token.startsWith("v1.")) return null;
  const parts = token.split(".");
  if (parts.length !== 3) return null;
  const [, encoded, sig] = parts;
  if (!encoded || !sig) return null;
  const expected = crypto
    .createHmac("sha256", getSessionSecret())
    .update(encoded, "utf-8")
    .digest("base64url");
  const sigBuf = Buffer.from(sig, "utf-8");
  const expBuf = Buffer.from(expected, "utf-8");
  if (sigBuf.length !== expBuf.length || !crypto.timingSafeEqual(sigBuf, expBuf)) {
    return null;
  }
  try {
    const parsed = JSON.parse(Buffer.from(encoded, "base64url").toString("utf-8")) as Partial<SignedSessionPayload>;
    if (
      !isValidHexId(parsed.uid) ||
      typeof parsed.un !== "string" ||
      typeof parsed.nm !== "string" ||
      typeof parsed.exp !== "number" ||
      !Number.isInteger(parsed.exp) ||
      parsed.exp <= Math.floor(Date.now() / 1000)
    ) {
      return null;
    }
    const ph = typeof parsed.ph === "string" ? parsed.ph : null;
    const rl: UserRole = parsed.rl === "admin" || isOwnerAccount(parsed.un) ? "admin" : "member";
    const iat = typeof parsed.iat === "number" && Number.isFinite(parsed.iat) ? parsed.iat : undefined;
    return {
      uid: parsed.uid,
      un: parsed.un,
      nm: parsed.nm,
      ph,
      rl,
      iat,
      exp: parsed.exp,
    };
  } catch {
    return null;
  }
}

export function getSignedSessionPayload(request: Request): SignedSessionPayload | null {
  const token = getSessionToken(request);
  if (!token) return null;
  return verifySignedSession(token);
}

export interface AccountUser {
  username?: string;
  email?: string;
  name: string;
  role?: UserRole;
  roleUpdatedAt?: number;
  createdAt?: number;
  lastLoginAt?: number;
  moderation?: ModerationStatus | null;
  unbannedAt?: number | null;
  password_salt?: string;
  password_hash?: string;
  photo?: string | null;
}

export interface SessionRecord {
  user_id: string;
  expires_at: number;
}

export interface DeletedAccountRecord {
  deletedAt: number;
  reason?: string;
  by?: string;
}

export interface AccountStore {
  users: Record<string, AccountUser>;
  sessions: Record<string, SessionRecord>;
  deletedAccounts?: Record<string, DeletedAccountRecord>;
}

export const withAccountLock = createMutex();

export function isValidHexId(value: unknown): value is string {
  return typeof value === "string" && /^[a-f0-9]{32}$/.test(value);
}

function isValidAccountStore(store: unknown): store is AccountStore {
  return Boolean(
    store &&
      typeof store === "object" &&
      !Array.isArray(store) &&
      typeof (store as AccountStore).users === "object" &&
      (store as AccountStore).users !== null &&
      !Array.isArray((store as AccountStore).users) &&
      typeof (store as AccountStore).sessions === "object" &&
      (store as AccountStore).sessions !== null &&
      !Array.isArray((store as AccountStore).sessions)
  );
}

async function readLocalAccountStore(): Promise<AccountStore> {
  try {
    const raw = await fsp.readFile(getAccountsPath(), "utf-8");
    const store = JSON.parse(raw) as unknown;
    if (!isValidAccountStore(store)) {
      throw new Error("Format data akun tidak valid.");
    }
    return store;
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

export async function readAccountStore(): Promise<AccountStore> {
  if (isCloudKvEnabled()) {
    try {
      const remote = await kvGetJson<AccountStore>(ACCOUNTS_KV_KEY);
      if (isValidAccountStore(remote)) {
        return remote;
      }
      const seed = await readLocalAccountStore();
      await kvSetJson(ACCOUNTS_KV_KEY, seed).catch(() => {});
      return seed;
    } catch {
      // Fallback to local/tmp store if KV transiently fails
    }
  }
  return readLocalAccountStore();
}

export async function writeAccountStore(store: AccountStore): Promise<void> {
  if (isCloudKvEnabled()) {
    try {
      await kvSetJson(ACCOUNTS_KV_KEY, store);
    } catch {
      // Continue writing local/tmp fallback
    }
  }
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

export function issueSessionCookie(
  store: AccountStore,
  userId: string,
  request: Request,
  userOverride?: { username: string; name: string; photo?: string | null; role?: UserRole }
): string {
  const expiresAt = Math.floor(Date.now() / 1000) + SESSION_MAX_AGE;
  const storedUser = store.users[userId];
  const username = userOverride?.username ?? storedUser?.username ?? "";
  const name = userOverride?.name ?? storedUser?.name ?? username;
  const photo =
    userOverride && "photo" in userOverride
      ? (userOverride.photo ?? null)
      : (storedUser?.photo ?? null);
  const role: UserRole = resolveUserRole({
    username,
    email: storedUser?.email,
    role: userOverride?.role ?? storedUser?.role,
  });

  const sessionToken =
    username && name
      ? signSessionPayload({ uid: userId, un: username, nm: name, ph: photo, rl: role, iat: Date.now(), exp: expiresAt })
      : crypto.randomBytes(32).toString("base64url");
  const sessionKey = crypto.createHash("sha256").update(sessionToken, "utf-8").digest("hex");
  store.sessions[sessionKey] = {
    user_id: userId,
    expires_at: expiresAt,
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

export async function getSessionModeration(
  request: Request
): Promise<ModerationStatus | null> {
  const token = getSessionToken(request);
  if (!token) return null;
  const signed = verifySignedSession(token);
  return withAccountLock(async () => {
    const store = await readAccountStore();
    let userId: string | null = signed ? signed.uid : null;
    if (!userId) {
      const sessionKey = crypto.createHash("sha256").update(token, "utf-8").digest("hex");
      const session = store.sessions[sessionKey];
      if (session && typeof session.user_id === "string") {
        userId = session.user_id;
      }
    }
    if (!userId) return null;
    const deleted = store.deletedAccounts?.[userId];
    if (deleted) {
      return {
        type: "ban",
        permanent: true,
        until: null,
        reason: deleted.reason,
        by: deleted.by,
        createdAt: deleted.deletedAt,
      };
    }
    return getActiveModeration(store.users[userId]);
  });
}

export async function getAuthenticatedUser(
  request: Request
): Promise<{
  userId: string;
  user: AccountUser & { username: string; name: string; role: UserRole; isOwner: boolean };
} | null> {
  const token = getSessionToken(request);
  if (!token) return null;

  const signed = verifySignedSession(token);
  if (signed) {
    return withAccountLock(async () => {
      const store = await readAccountStore();
      if (store.deletedAccounts?.[signed.uid]) {
        return null;
      }
      const storedUser = store.users[signed.uid];
      if (getActiveModeration(storedUser)) {
        return null;
      }
      const username =
        (storedUser && typeof storedUser.username === "string" ? storedUser.username : null) ??
        signed.un;
      const email = storedUser && typeof storedUser.email === "string" ? storedUser.email : undefined;
      const cloudKv = isCloudKvEnabled();
      const storedRoleUpdatedAt =
        storedUser && typeof storedUser.roleUpdatedAt === "number" && Number.isFinite(storedUser.roleUpdatedAt)
          ? storedUser.roleUpdatedAt
          : 0;
      const cookieIssuedAt = typeof signed.iat === "number" ? signed.iat : 0;
      let effectiveRoleInput: string | null | undefined;
      if (isOwnerAccount(username, email)) {
        effectiveRoleInput = "admin";
      } else if (cloudKv) {
        effectiveRoleInput = storedUser?.role ?? signed.rl;
      } else if (storedRoleUpdatedAt > 0 && storedRoleUpdatedAt >= cookieIssuedAt) {
        // Explicit Owner promote/unadmin action on this server instance takes priority
        effectiveRoleInput = storedUser?.role ?? "member";
      } else if (storedUser?.role === "admin" || signed.rl === "admin") {
        // Keep promoted Admin permanent across Vercel cold starts until Owner explicitly unadmins
        effectiveRoleInput = "admin";
      } else {
        effectiveRoleInput = storedUser?.role ?? signed.rl;
      }
      const role = resolveUserRole({
        username,
        email,
        role: effectiveRoleInput,
      });
      const storedName = storedUser && typeof storedUser.name === "string" && storedUser.name ? storedUser.name : null;
      const storedPhoto = storedUser && typeof storedUser.photo === "string" && storedUser.photo ? storedUser.photo : null;
      const resolvedName = cloudKv
        ? (storedName || signed.nm || signed.un)
        : (signed.nm || storedName || signed.un);
      const resolvedPhoto = cloudKv
        ? (storedPhoto ?? signed.ph ?? null)
        : (signed.ph ?? storedPhoto ?? null);
      const mergedUser: AccountUser & { username: string; name: string; role: UserRole; isOwner: boolean } = {
        ...(storedUser && typeof storedUser === "object" ? storedUser : {}),
        username,
        name: resolvedName,
        photo: resolvedPhoto,
        role,
        isOwner: isOwnerAccount(username, email),
      };
      // Ensure accounts arriving with a valid signed session stay synced in the store
      if (!storedUser && username) {
        store.users[signed.uid] = {
          username,
          name: mergedUser.name,
          role,
          photo: mergedUser.photo ?? null,
          lastLoginAt: Date.now(),
        };
        await writeAccountStore(store).catch(() => {});
      } else if (
        storedUser &&
        !cloudKv &&
        (storedUser.name !== mergedUser.name ||
          (storedUser.photo ?? null) !== (mergedUser.photo ?? null) ||
          storedUser.role !== role)
      ) {
        storedUser.name = mergedUser.name;
        storedUser.photo = mergedUser.photo ?? null;
        storedUser.role = role;
        await writeAccountStore(store).catch(() => {});
      }
      return { userId: signed.uid, user: mergedUser };
    });
  }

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
    if (getActiveModeration(user)) {
      return null;
    }
    const role = resolveUserRole(user);
    return {
      userId,
      user: {
        ...user,
        username: user.username,
        name: user.name,
        role,
        isOwner: isOwnerAccount(user.username, user.email),
      },
    };
  });
}
