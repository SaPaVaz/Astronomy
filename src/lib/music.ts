import fsp from "node:fs/promises";
import { isValidHexId } from "./auth";
import { createMutex, getMusicIndexPath, writeJsonAtomic } from "./storage";

export const MAX_MUSIC_SIZE = 50 * 1024 * 1024;
export const MAX_MUSIC_TRACKS = Number.POSITIVE_INFINITY;

export const MUSIC_FORMATS: Record<string, [string, string]> = {
  ".mp3": ["audio/mpeg", "MP3"],
  ".wav": ["audio/wav", "WAV"],
  ".ogg": ["audio/ogg", "OGG"],
  ".webm": ["audio/webm", "WEBM"],
  ".m4a": ["audio/mp4", "M4A"],
  ".mp4": ["audio/mp4", "MP4"],
  ".aac": ["audio/aac", "AAC"],
  ".opus": ["audio/ogg", "OPUS"],
  ".flac": ["audio/flac", "FLAC"],
};

export interface MusicTrack {
  id: string;
  name: string;
  extension: string;
  size: number;
  account_id?: string;
}

export const withMusicLock = createMutex();

export async function readMusicLibrary(): Promise<MusicTrack[]> {
  let parsed: unknown;
  try {
    const raw = await fsp.readFile(getMusicIndexPath(), "utf-8");
    parsed = JSON.parse(raw);
  } catch (error) {
    if ((error as NodeJS.ErrnoException)?.code === "ENOENT") {
      return [];
    }
    throw new Error(
      `Daftar musik tidak dapat dibaca: ${error instanceof Error ? error.message : String(error)}`
    );
  }
  if (!Array.isArray(parsed)) {
    throw new Error("Format daftar musik tidak valid.");
  }
  for (const track of parsed) {
    if (
      !track ||
      typeof track !== "object" ||
      Array.isArray(track) ||
      !isValidHexId((track as MusicTrack).id) ||
      typeof (track as MusicTrack).extension !== "string" ||
      !((track as MusicTrack).extension in MUSIC_FORMATS) ||
      typeof (track as MusicTrack).name !== "string" ||
      !(track as MusicTrack).name ||
      (track as MusicTrack).name.length > 180 ||
      typeof (track as MusicTrack).size !== "number" ||
      !Number.isInteger((track as MusicTrack).size) ||
      (track as MusicTrack).size < 1 ||
      (track as MusicTrack).size > MAX_MUSIC_SIZE ||
      ("account_id" in track && !isValidHexId((track as MusicTrack).account_id))
    ) {
      throw new Error("Data lagu di daftar musik tidak valid.");
    }
  }
  return parsed as MusicTrack[];
}

export async function writeMusicLibrary(tracks: MusicTrack[]): Promise<void> {
  await writeJsonAtomic(getMusicIndexPath(), tracks);
}

export function isValidMusicAudio(extension: string, data: Buffer): boolean {
  if (extension === ".mp3") {
    return (
      (data.length >= 3 && data.subarray(0, 3).toString("ascii") === "ID3") ||
      (data.length > 1 && data[0] === 0xff && (data[1] & 0xe0) === 0xe0)
    );
  }
  if (extension === ".wav") {
    return (
      data.length >= 12 &&
      data.subarray(0, 4).toString("ascii") === "RIFF" &&
      data.subarray(8, 12).toString("ascii") === "WAVE"
    );
  }
  if (extension === ".ogg" || extension === ".opus") {
    return data.length >= 4 && data.subarray(0, 4).toString("ascii") === "OggS";
  }
  if (extension === ".webm") {
    return (
      data.length >= 4 &&
      data[0] === 0x1a &&
      data[1] === 0x45 &&
      data[2] === 0xdf &&
      data[3] === 0xa3
    );
  }
  if (extension === ".m4a" || extension === ".mp4") {
    return data.length >= 12 && data.subarray(4, 8).toString("ascii") === "ftyp";
  }
  if (extension === ".aac") {
    return data.length > 1 && data[0] === 0xff && (data[1] & 0xf6) === 0xf0;
  }
  if (extension === ".flac") {
    return data.length >= 4 && data.subarray(0, 4).toString("ascii") === "fLaC";
  }
  return false;
}
