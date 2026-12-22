import crypto from "node:crypto";
import {
  formatModerationMessage,
  getActiveModeration,
  hashPassword,
  isSameOrigin,
  issueSessionCookie,
  normalizeUsername,
  readAccountStore,
  readJsonBody,
  validatePassword,
  withAccountLock,
  writeAccountStore,
} from "@/lib/auth";
import { jsonResponse } from "@/lib/storage";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: Request) {
  if (!isSameOrigin(request)) {
    return jsonResponse(403, { error: "Permintaan lintas situs ditolak." });
  }

  const parsed = await readJsonBody(request, 8192);
  if ("errorResponse" in parsed) {
    return parsed.errorResponse;
  }

  let username: string;
  let password: string;
  try {
    username = normalizeUsername(parsed.body.username);
    password = validatePassword(parsed.body.password);
  } catch (error) {
    return jsonResponse(400, {
      error: error instanceof Error ? error.message : String(error),
    });
  }

  try {
    const result = await withAccountLock(async () => {
      const store = await readAccountStore();
      const match = Object.entries(store.users).find(([, user]) => {
        if (!user || typeof user !== "object") return false;
        const u = typeof user.username === "string" ? user.username.trim().toLowerCase() : "";
        const e = typeof user.email === "string" ? user.email.trim().toLowerCase() : "";
        return u === username || e === username;
      });
      if (!match) {
        hashPassword(password, Buffer.alloc(16));
        return { unauthorized: true as const };
      }
      const [userId, user] = match;
      if (typeof user.password_salt !== "string" || typeof user.password_hash !== "string") {
        return { unauthorized: true as const };
      }
      const salt = Buffer.from(user.password_salt, "hex");
      const expectedHash = Buffer.from(user.password_hash, "hex");
      if (
        salt.length !== 16 ||
        expectedHash.length !== 32 ||
        !crypto.timingSafeEqual(hashPassword(password, salt), expectedHash)
      ) {
        return { unauthorized: true as const };
      }
      const moderation = getActiveModeration(user);
      user.lastLoginAt = Date.now();
      const cookieHeader = issueSessionCookie(store, userId, request);
      if (moderation) {
        return { blocked: true as const, moderation, cookieHeader };
      }
      await writeAccountStore(store);
      return { unauthorized: false as const, blocked: false as const, cookieHeader };
    });

    if ("blocked" in result && result.blocked) {
      return jsonResponse(
        403,
        {
          error: formatModerationMessage(result.moderation),
          moderation: result.moderation,
        },
        { "Set-Cookie": result.cookieHeader }
      );
    }
    if (result.unauthorized) {
      return jsonResponse(401, { error: "Nama pengguna atau kata sandi salah." });
    }
    return jsonResponse(200, { ok: true }, { "Set-Cookie": result.cookieHeader });
  } catch (error) {
    return jsonResponse(500, {
      error: `Akun tidak dapat dibaca atau sesi tidak dapat disimpan: ${
        error instanceof Error ? error.message : String(error)
      }`,
    });
  }
}
