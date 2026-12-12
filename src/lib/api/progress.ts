import { getAuthenticatedUser, isSameOrigin } from "@/lib/auth";
import { readProgress, validateProgressPayload, writeProgress } from "@/lib/progress";
import { jsonResponse } from "@/lib/storage";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  let authenticated;
  try {
    authenticated = await getAuthenticatedUser(request);
  } catch (error) {
    return jsonResponse(500, {
      error: error instanceof Error ? error.message : String(error),
    });
  }

  try {
    const saved = await readProgress(authenticated ? authenticated.userId : null);
    return jsonResponse(200, saved);
  } catch (error) {
    return jsonResponse(500, {
      error: error instanceof Error ? error.message : String(error),
    });
  }
}

export async function POST(request: Request) {
  if (!isSameOrigin(request)) {
    return jsonResponse(403, { error: "Permintaan lintas situs ditolak." });
  }

  let rawBytes: Uint8Array;
  try {
    rawBytes = new Uint8Array(await request.arrayBuffer());
  } catch {
    return jsonResponse(400, { error: "Progress tidak dapat dibaca." });
  }

  if (rawBytes.byteLength <= 0 || rawBytes.byteLength > 65536) {
    return jsonResponse(413, { error: "Ukuran progress tidak valid." });
  }

  let parsed: unknown;
  try {
    const text = new TextDecoder("utf-8", { fatal: true }).decode(rawBytes);
    parsed = JSON.parse(text);
  } catch (error) {
    return jsonResponse(400, {
      error: `JSON progress tidak valid: ${error instanceof Error ? error.message : String(error)}`,
    });
  }

  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    return jsonResponse(400, { error: "Progress harus berupa objek JSON." });
  }

  const progressObj = parsed as Record<string, unknown>;
  const validation = validateProgressPayload(progressObj);
  if ("error" in validation) {
    return jsonResponse(400, { error: validation.error });
  }

  let authenticated;
  try {
    authenticated = await getAuthenticatedUser(request);
  } catch (error) {
    return jsonResponse(500, {
      error: error instanceof Error ? error.message : String(error),
    });
  }

  const accountId = authenticated ? authenticated.userId : null;
  const payloadAccountId = progressObj.accountId === undefined ? null : progressObj.accountId;
  if (payloadAccountId !== accountId) {
    return jsonResponse(409, {
      error: "Akun berubah. Muat ulang halaman sebelum menyimpan progress.",
    });
  }

  try {
    await writeProgress(accountId, validation.data);
  } catch (error) {
    return jsonResponse(500, {
      error: `Progress tidak dapat disimpan: ${
        error instanceof Error ? error.message : String(error)
      }`,
    });
  }

  return jsonResponse(200, { ok: true });
}
