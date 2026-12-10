import crypto from "node:crypto";
import {
  clearSessionCookie,
  getSessionToken,
  isSameOrigin,
  readAccountStore,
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

  const token = getSessionToken(request);
  if (token) {
    const sessionKey = crypto.createHash("sha256").update(token, "utf-8").digest("hex");
    try {
      await withAccountLock(async () => {
        const store = await readAccountStore();
        delete store.sessions[sessionKey];
        await writeAccountStore(store);
      });
    } catch (error) {
      return jsonResponse(500, {
        error: `Tidak dapat mengakhiri sesi akun: ${
          error instanceof Error ? error.message : String(error)
        }`,
      });
    }
  }

  return jsonResponse(200, { ok: true }, { "Set-Cookie": clearSessionCookie(request) });
}
