import fsp from "node:fs/promises";
import path from "node:path";
import {
  getAuthenticatedUser,
  isSameOrigin,
  issueSessionCookie,
  readAccountStore,
  readJsonBody,
  withAccountLock,
  writeAccountStore,
} from "@/lib/auth";
import { isCloudKvEnabled, kvGetString, kvSetString } from "@/lib/cloud-kv";
import { getProfilePhotoDir, jsonResponse, writeFileAtomic } from "@/lib/storage";

const PHOTO_MIME_TYPES: Record<string, string> = {
  png: "image/png",
  jpg: "image/jpeg",
  webp: "image/webp",
};

const IMAGE_DATA_PREFIXES: Array<{
  prefix: string;
  extension: "png" | "jpg" | "webp";
  validate: (data: Buffer) => boolean;
}> = [
  {
    prefix: "data:image/png;base64,",
    extension: "png",
    validate: (data) =>
      data.length >= 8 &&
      data[0] === 0x89 &&
      data[1] === 0x50 &&
      data[2] === 0x4e &&
      data[3] === 0x47 &&
      data[4] === 0x0d &&
      data[5] === 0x0a &&
      data[6] === 0x1a &&
      data[7] === 0x0a,
  },
  {
    prefix: "data:image/jpeg;base64,",
    extension: "jpg",
    validate: (data) => data.length >= 3 && data[0] === 0xff && data[1] === 0xd8 && data[2] === 0xff,
  },
  {
    prefix: "data:image/webp;base64,",
    extension: "webp",
    validate: (data) =>
      data.length >= 12 &&
      data.subarray(0, 4).toString("ascii") === "RIFF" &&
      data.subarray(8, 12).toString("ascii") === "WEBP",
  },
];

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

  const { userId, user } = authenticated;
  const extension = typeof user.photo === "string" ? user.photo : "";
  const mimeType = PHOTO_MIME_TYPES[extension];
  if (!mimeType) {
    return jsonResponse(404, { error: "Foto profil belum tersedia." });
  }

  let photo: Buffer | null = null;
  let lastError: unknown = null;
  if (isCloudKvEnabled()) {
    try {
      const remoteBase64 = await kvGetString(`astronomy:photo:${userId}`);
      if (remoteBase64) photo = Buffer.from(remoteBase64, "base64");
    } catch {}
  }
  const candidatePaths = [
    path.join(getProfilePhotoDir(), `${userId}.${extension}`),
    path.join(process.cwd(), "data", "profile-photos", `${userId}.${extension}`),
  ];
  if (!photo) {
    for (const candidate of candidatePaths) {
      try {
        photo = await fsp.readFile(candidate);
        break;
      } catch (error) {
        lastError = error;
      }
    }
  }
  if (!photo) {
    const isNotFound = (lastError as NodeJS.ErrnoException)?.code === "ENOENT";
    return jsonResponse(isNotFound ? 404 : 500, {
      error: isNotFound
        ? "Foto profil belum tersedia."
        : `Foto profil tidak dapat dibaca: ${lastError instanceof Error ? lastError.message : String(lastError)}`,
    });
  }
  return new Response(new Uint8Array(photo), {
    status: 200,
    headers: {
      "Content-Type": mimeType,
      "Content-Length": String(photo.byteLength),
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff",
    },
  });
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

  const parsed = await readJsonBody(request, 3 * 1024 * 1024);
  if ("errorResponse" in parsed) {
    return parsed.errorResponse;
  }

  const dataUrl = parsed.body.dataUrl;
  if (typeof dataUrl !== "string" || dataUrl.length > 2_900_000) {
    return jsonResponse(400, { error: "Format atau ukuran foto tidak valid." });
  }

  const format = IMAGE_DATA_PREFIXES.find((item) => dataUrl.startsWith(item.prefix));
  if (!format) {
    return jsonResponse(400, { error: "Gunakan foto PNG, JPG, atau WebP." });
  }

  const base64Payload = dataUrl.slice(format.prefix.length);
  if (!/^[A-Za-z0-9+/]*={0,2}$/.test(base64Payload) || base64Payload.length % 4 !== 0) {
    return jsonResponse(400, { error: "Data foto tidak valid." });
  }

  const photo = Buffer.from(base64Payload, "base64");
  if (!photo.length || photo.length > 2 * 1024 * 1024 || !format.validate(photo)) {
    return jsonResponse(400, { error: "Foto rusak atau ukurannya melebihi 2 MB." });
  }

  const { userId } = authenticated;
  const photoDir = getProfilePhotoDir();
  const photoPath = path.join(photoDir, `${userId}.${format.extension}`);

  let cookieHeader: string | undefined;
  try {
    await writeFileAtomic(photoPath, photo);
    if (isCloudKvEnabled()) {
      await kvSetString(`astronomy:photo:${userId}`, base64Payload).catch(() => {});
    }
    const updateResult = await withAccountLock(async () => {
      const store = await readAccountStore();
      const storedUser = store.users[userId];
      const previous = storedUser && typeof storedUser === "object" ? storedUser.photo : null;
      const currentName = authenticated.user.name || storedUser?.name || authenticated.user.username;
      if (storedUser && typeof storedUser === "object") {
        storedUser.photo = format.extension;
        if (authenticated.user.name) {
          storedUser.name = authenticated.user.name;
        }
      } else {
        store.users[userId] = {
          username: authenticated.user.username,
          name: currentName,
          role: authenticated.user.role,
          photo: format.extension,
        };
      }
      const nextCookie = issueSessionCookie(store, userId, request, {
        username: authenticated.user.username,
        name: currentName,
        photo: format.extension,
        role: authenticated.user.role,
      });
      await writeAccountStore(store);
      return { previous, nextCookie };
    });
    cookieHeader = updateResult.nextCookie;

    if (
      typeof updateResult.previous === "string" &&
      updateResult.previous in PHOTO_MIME_TYPES &&
      updateResult.previous !== format.extension
    ) {
      await fsp.unlink(path.join(photoDir, `${userId}.${updateResult.previous}`)).catch(() => {});
    }
  } catch (error) {
    return jsonResponse(500, {
      error: `Foto profil tidak dapat disimpan: ${error instanceof Error ? error.message : String(error)}`,
    });
  }

  return jsonResponse(200, { ok: true }, cookieHeader ? { "Set-Cookie": cookieHeader } : undefined);
}
