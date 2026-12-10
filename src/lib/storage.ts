import crypto from "node:crypto";
import fs from "node:fs";
import fsp from "node:fs/promises";
import os from "node:os";
import path from "node:path";

const SEED_DATA_DIR = path.join(process.cwd(), "data");
const IS_SERVERLESS = Boolean(process.env.VERCEL || process.env.AWS_LAMBDA_FUNCTION_NAME);
const RUNTIME_DATA_DIR = IS_SERVERLESS
  ? path.join(os.tmpdir(), "astronomy-data")
  : SEED_DATA_DIR;

let initialized = false;

function copyDirSyncIfMissing(src: string, dest: string) {
  if (!fs.existsSync(src)) return;
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const srcPath = path.join(src, entry.name);
    const destPath = path.join(dest, entry.name);
    if (entry.isDirectory()) {
      copyDirSyncIfMissing(srcPath, destPath);
    } else if (!fs.existsSync(destPath)) {
      fs.copyFileSync(srcPath, destPath);
    }
  }
}

export function getDataDir(): string {
  if (!initialized) {
    fs.mkdirSync(RUNTIME_DATA_DIR, { recursive: true });
    if (IS_SERVERLESS) {
      copyDirSyncIfMissing(SEED_DATA_DIR, RUNTIME_DATA_DIR);
    }
    fs.mkdirSync(path.join(RUNTIME_DATA_DIR, "account-progress"), { recursive: true });
    fs.mkdirSync(path.join(RUNTIME_DATA_DIR, "profile-photos"), { recursive: true });
    fs.mkdirSync(path.join(RUNTIME_DATA_DIR, "music"), { recursive: true });
    initialized = true;
  }
  return RUNTIME_DATA_DIR;
}

export function getAccountsPath(): string {
  return path.join(getDataDir(), "accounts.json");
}

export function getGuestProgressPath(): string {
  return path.join(getDataDir(), "progress.json");
}

export function getAccountProgressDir(): string {
  return path.join(getDataDir(), "account-progress");
}

export function getProfilePhotoDir(): string {
  return path.join(getDataDir(), "profile-photos");
}

export function getMusicDir(): string {
  return path.join(getDataDir(), "music");
}

export function getMusicIndexPath(): string {
  return path.join(getDataDir(), "music", "index.json");
}

export function createMutex() {
  let chain: Promise<void> = Promise.resolve();
  return async function withLock<T>(fn: () => Promise<T>): Promise<T> {
    const previous = chain;
    let release!: () => void;
    chain = new Promise<void>((resolve) => {
      release = resolve;
    });
    await previous;
    try {
      return await fn();
    } finally {
      release();
    }
  };
}

export async function writeFileAtomic(targetPath: string, content: string | Buffer): Promise<void> {
  await fsp.mkdir(path.dirname(targetPath), { recursive: true });
  const tempPath = `${targetPath}.${crypto.randomBytes(6).toString("hex")}.tmp`;
  await fsp.writeFile(tempPath, content);
  await fsp.rename(tempPath, targetPath);
}

export async function writeJsonAtomic(targetPath: string, data: unknown): Promise<void> {
  await writeFileAtomic(targetPath, JSON.stringify(data, null, 2));
}

export function jsonResponse(
  status: number,
  data: unknown,
  extraHeaders?: Record<string, string>
): Response {
  const headers = new Headers({
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
  });
  if (extraHeaders) {
    for (const [key, value] of Object.entries(extraHeaders)) {
      headers.set(key, value);
    }
  }
  return new Response(JSON.stringify(data), { status, headers });
}
