import {
  getAuthenticatedUser,
  isSameOrigin,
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

  try {
    const result = await withAccountLock(async () => {
      const store = await readAccountStore();
      const user = store.users[authenticated.userId];
      if (!user || typeof user !== "object") {
        return { notFound: true as const };
      }
      user.name = name;
      await writeAccountStore(store);
      return { notFound: false as const };
    });

    if (result.notFound) {
      return jsonResponse(401, { error: "Akun tidak ditemukan. Silakan masuk kembali." });
    }
  } catch (error) {
    return jsonResponse(500, {
      error: `Nama akun tidak dapat disimpan: ${error instanceof Error ? error.message : String(error)}`,
    });
  }

  return jsonResponse(200, { ok: true });
}
