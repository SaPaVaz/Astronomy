import crypto from "node:crypto";
import {
  hashPassword,
  isOwnerAccount,
  isSameOrigin,
  issueSessionCookie,
  normalizeUsername,
  readAccountStore,
  readJsonBody,
  validateDisplayName,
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
  let name: string;
  try {
    username = normalizeUsername(parsed.body.username);
    password = validatePassword(parsed.body.password);
    name = validateDisplayName(parsed.body.name ?? username);
  } catch (error) {
    return jsonResponse(400, {
      error: error instanceof Error ? error.message : String(error),
    });
  }

  const userId = crypto.randomBytes(16).toString("hex");
  const salt = crypto.randomBytes(16);
  const now = Date.now();
  const user = {
    username,
    name,
    role: isOwnerAccount(username) ? ("admin" as const) : ("member" as const),
    createdAt: now,
    lastLoginAt: now,
    password_salt: salt.toString("hex"),
    password_hash: hashPassword(password, salt).toString("hex"),
    photo: null,
  };

  try {
    const result = await withAccountLock(async () => {
      const store = await readAccountStore();
      const exists = Object.values(store.users).some(
        (existing) => existing && typeof existing === "object" && existing.username === username
      );
      if (exists) {
        return { conflict: true as const };
      }
      store.users[userId] = user;
      const cookieHeader = issueSessionCookie(store, userId, request);
      await writeAccountStore(store);
      return { conflict: false as const, cookieHeader };
    });

    if (result.conflict) {
      return jsonResponse(409, { error: "Nama pengguna sudah digunakan." });
    }
    return jsonResponse(201, { ok: true }, { "Set-Cookie": result.cookieHeader });
  } catch (error) {
    return jsonResponse(500, {
      error: `Akun tidak dapat disimpan: ${error instanceof Error ? error.message : String(error)}`,
    });
  }
}
