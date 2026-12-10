import crypto from "node:crypto";
import path from "node:path";
import { getAuthenticatedUser, isSameOrigin } from "@/lib/auth";
import {
  isValidMusicAudio,
  MAX_MUSIC_SIZE,
  MAX_MUSIC_TRACKS,
  MUSIC_FORMATS,
  readMusicLibrary,
  withMusicLock,
  writeMusicLibrary,
} from "@/lib/music";
import { getMusicDir, jsonResponse, writeFileAtomic } from "@/lib/storage";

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

  if (!authenticated) {
    return jsonResponse(401, { error: "Masuk ke akun terlebih dahulu." });
  }

  const accountId = authenticated.userId;
  try {
    const tracks = await withMusicLock(async () => {
      const allTracks = await readMusicLibrary();
      return allTracks.filter((track) => track.account_id === accountId);
    });
    return jsonResponse(200, {
      tracks: tracks.map((track) => ({
        id: track.id,
        name: track.name,
        size: track.size,
      })),
    });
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

  const encodedName = request.headers.get("x-music-filename") || "";
  if (!encodedName || encodedName.length > 1000) {
    return jsonResponse(400, { error: "Nama file musik tidak valid." });
  }

  let decodedName: string;
  try {
    decodedName = decodeURIComponent(encodedName).replace(/\\/g, "/");
  } catch {
    return jsonResponse(400, { error: "Nama file musik tidak valid." });
  }

  const filename = path.posix.basename(decodedName).trim();
  const extension = path.posix.extname(filename).toLowerCase();
  if (
    !filename ||
    filename.length > 180 ||
    [...filename].some((ch) => ch.charCodeAt(0) < 32 || ch.charCodeAt(0) === 127) ||
    !(extension in MUSIC_FORMATS)
  ) {
    return jsonResponse(400, {
      error: "Gunakan file MP3, WAV, OGG, WebM, M4A, MP4, AAC, OPUS, atau FLAC.",
    });
  }

  const contentType = (request.headers.get("content-type") || "").split(";", 1)[0].trim().toLowerCase();
  const expectedType = MUSIC_FORMATS[extension][0];
  if (contentType !== expectedType && contentType !== "application/octet-stream") {
    return jsonResponse(415, { error: "Jenis file musik tidak cocok dengan ekstensinya." });
  }

  const audioBuffer = Buffer.from(await request.arrayBuffer());
  if (audioBuffer.length <= 0 || audioBuffer.length > MAX_MUSIC_SIZE) {
    return jsonResponse(413, { error: "Ukuran file musik maksimal 20 MB." });
  }
  if (!isValidMusicAudio(extension, audioBuffer)) {
    return jsonResponse(400, { error: "Isi file tidak cocok dengan format musik yang dipilih." });
  }

  const accountId = authenticated.userId;
  const musicId = crypto.randomBytes(16).toString("hex");
  const audioPath = path.join(getMusicDir(), `${musicId}${extension}`);

  try {
    const result = await withMusicLock(async () => {
      const tracks = await readMusicLibrary();
      const accountTracks = tracks.filter((track) => track.account_id === accountId);
      if (accountTracks.length >= MAX_MUSIC_TRACKS) {
        return { full: true as const };
      }
      await writeFileAtomic(audioPath, audioBuffer);
      tracks.push({
        id: musicId,
        name: filename,
        extension,
        size: audioBuffer.length,
        account_id: accountId,
      });
      await writeMusicLibrary(tracks);
      return { full: false as const };
    });

    if (result.full) {
      return jsonResponse(409, {
        error: "Perpustakaan musik penuh. Hapus lagu lama terlebih dahulu.",
      });
    }
  } catch (error) {
    return jsonResponse(500, {
      error: `File musik tidak dapat disimpan: ${
        error instanceof Error ? error.message : String(error)
      }`,
    });
  }

  return jsonResponse(201, { ok: true, track: { id: musicId, name: filename } });
}
