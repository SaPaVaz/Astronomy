import {
  getAuthenticatedUser,
  isSameOrigin,
  issueSessionCookie,
  readAccountStore,
  readJsonBody,
  validateDisplayName,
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

  let authenticated;
  try {
    authenticated = await getAuthenticatedUser(request);
  } catch (error) {
    return jsonResponse(500, {
      error: error instanceof Error ? error.message : String(error),
    });
  }

  if (!authenticated) {
    return jsonResponse(401, { error: "Masuk ke akun terlebih dahulu." });
  }

  const parsed = await readJsonBody(request, 4096);
  if ("errorResponse" in parsed) {
    return parsed.errorResponse;
  }

  let name: string;
  try {
    name = validateDisplayName(parsed.body.name);
  } catch (error) {
    return jsonResponse(400, {
      error: error instanceof Error ? error.message : String(error),
    });
  }

  let cookieHeader: string | undefined;
  try {
    cookieHeader = await withAccountLock(async () => {
      const store = await readAccountStore();
      const existing = store.users[authenticated.userId];
      if (existing && typeof existing === "object") {
        existing.name = name;
      } else {
        store.users[authenticated.userId] = {
          username: authenticated.user.username,
          name,
          photo: authenticated.user.photo ?? null,
        };
      }
      const nextCookie = issueSessionCookie(store, authenticated.userId, request, {
        username: authenticated.user.username,
        name,
        photo: existing?.photo ?? authenticated.user.photo ?? null,
      });
      await writeAccountStore(store);
      return nextCookie;
    });
  } catch (error) {
    return jsonResponse(500, {
      error: `Nama akun tidak dapat disimpan: ${error instanceof Error ? error.message : String(error)}`,
    });
  }

  return jsonResponse(200, { ok: true }, cookieHeader ? { "Set-Cookie": cookieHeader } : undefined);
}
