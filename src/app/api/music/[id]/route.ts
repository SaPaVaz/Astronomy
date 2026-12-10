import fsp from "node:fs/promises";
import path from "node:path";
import { getAuthenticatedUser, isSameOrigin, isValidHexId } from "@/lib/auth";
import { MUSIC_FORMATS, readMusicLibrary, withMusicLock, writeMusicLibrary } from "@/lib/music";
import { getMusicDir, jsonResponse } from "@/lib/storage";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

type RouteContext = { params: Promise<{ id: string }> };

export async function GET(request: Request, context: RouteContext) {
  const { id: musicId } = await context.params;
  if (!isValidHexId(musicId)) {
    return new Response("Not Found", { status: 404 });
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

  const accountId = authenticated.userId;
  let track;
  try {
    track = await withMusicLock(async () => {
      const tracks = await readMusicLibrary();
      return tracks.find((item) => item.id === musicId && item.account_id === accountId) ?? null;
    });
  } catch (error) {
    return jsonResponse(500, {
      error: error instanceof Error ? error.message : String(error),
    });
  }

  if (!track) {
    return new Response("Not Found", { status: 404 });
  }

  const audioPath = path.join(getMusicDir(), `${musicId}${track.extension}`);
  let audioData: Buffer;
  try {
    audioData = await fsp.readFile(audioPath);
  } catch (error) {
    if ((error as NodeJS.ErrnoException)?.code === "ENOENT") {
      return jsonResponse(404, { error: "File musik tidak ditemukan." });
    }
    return jsonResponse(500, {
      error: `File musik tidak dapat dibaca: ${
        error instanceof Error ? error.message : String(error)
      }`,
    });
  }

  let status = 200;
  let responseData = audioData;
  let contentRange: string | null = null;

  const rangeHeader = request.headers.get("range");
  if (rangeHeader) {
    try {
      const eqIndex = rangeHeader.indexOf("=");
      if (eqIndex === -1) throw new Error("Invalid range");
      const unit = rangeHeader.slice(0, eqIndex);
      const value = rangeHeader.slice(eqIndex + 1);
      if (unit !== "bytes" || value.includes(",")) throw new Error("Invalid range");
      const dashIndex = value.indexOf("-");
      if (dashIndex === -1) throw new Error("Invalid range");
      const first = value.slice(0, dashIndex);
      const last = value.slice(dashIndex + 1);

      let rangeStart: number;
      let rangeEnd: number;
      if (first) {
        rangeStart = Number.parseInt(first, 10);
        rangeEnd = last ? Number.parseInt(last, 10) : audioData.length - 1;
      } else {
        const suffixLength = Number.parseInt(last, 10);
        if (!Number.isFinite(suffixLength) || suffixLength <= 0) throw new Error("Invalid range");
        rangeStart = Math.max(0, audioData.length - suffixLength);
        rangeEnd = audioData.length - 1;
      }

      if (
        !Number.isFinite(rangeStart) ||
        !Number.isFinite(rangeEnd) ||
        rangeStart < 0 ||
        rangeStart >= audioData.length ||
        rangeEnd < rangeStart
      ) {
        throw new Error("Range out of bounds");
      }

      rangeEnd = Math.min(rangeEnd, audioData.length - 1);
      responseData = audioData.subarray(rangeStart, rangeEnd + 1);
      contentRange = `bytes ${rangeStart}-${rangeEnd}/${audioData.length}`;
      status = 206;
    } catch {
      return new Response(null, {
        status: 416,
        headers: {
          "Content-Range": `bytes */${audioData.length}`,
          "Content-Length": "0",
        },
      });
    }
  }

  const headers = new Headers({
    "Content-Type": MUSIC_FORMATS[track.extension][0],
    "Content-Length": String(responseData.byteLength),
    "Accept-Ranges": "bytes",
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
  });
  if (contentRange) {
    headers.set("Content-Range", contentRange);
  }

  return new Response(new Uint8Array(responseData), { status, headers });
}

export async function DELETE(request: Request, context: RouteContext) {
  const { id: musicId } = await context.params;
  if (!isSameOrigin(request)) {
    return jsonResponse(403, { error: "Permintaan lintas situs ditolak." });
  }
  if (!isValidHexId(musicId)) {
    return new Response("Not Found", { status: 404 });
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

  const accountId = authenticated.userId;
  try {
    const found = await withMusicLock(async () => {
      const tracks = await readMusicLibrary();
      const track = tracks.find((item) => item.id === musicId && item.account_id === accountId);
      if (!track) return false;
      await writeMusicLibrary(tracks.filter((item) => item.id !== musicId));
      await fsp.unlink(path.join(getMusicDir(), `${musicId}${track.extension}`)).catch(() => {});
      return true;
    });

    if (!found) {
      return new Response("Not Found", { status: 404 });
    }
  } catch (error) {
    return jsonResponse(500, {
      error: `File musik tidak dapat dihapus: ${
        error instanceof Error ? error.message : String(error)
      }`,
    });
  }

  return jsonResponse(200, { ok: true });
}
