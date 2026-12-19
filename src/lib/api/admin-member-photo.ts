import fsp from "node:fs/promises";
import path from "node:path";
import { getAuthenticatedUser, readAccountStore, withAccountLock } from "@/lib/auth";
import { isCloudKvEnabled, kvGetString } from "@/lib/cloud-kv";
import { getProfilePhotoDir, jsonResponse } from "@/lib/storage";

const PHOTO_MIME_TYPES: Record<string, string> = {
  png: "image/png",
  jpg: "image/jpeg",
  webp: "image/webp",
};

export async function GET(
  request: Request,
  context: { params: Promise<{ id: string }> }
) {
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
  if (authenticated.user.role !== "admin") {
    return jsonResponse(403, { error: "Akses ditolak. Khusus Admin." });
  }

  const { id } = await context.params;
  if (!id || !/^[a-f0-9]{32,64}$/.test(id)) {
    return jsonResponse(400, { error: "ID akun tidak valid." });
  }

  let extension = "";
  try {
    extension = await withAccountLock(async () => {
      const store = await readAccountStore();
      const target = store.users[id];
      const storedExt = target && typeof target.photo === "string" ? target.photo : "";
      if (id === authenticated.userId && typeof authenticated.user.photo === "string" && authenticated.user.photo) {
        return isCloudKvEnabled() ? (storedExt || authenticated.user.photo) : authenticated.user.photo;
      }
      return storedExt;
    });
  } catch (error) {
    return jsonResponse(500, {
      error: error instanceof Error ? error.message : String(error),
    });
  }

  const mimeType = PHOTO_MIME_TYPES[extension];
  if (!mimeType) {
    return jsonResponse(404, { error: "Foto profil belum tersedia." });
  }

  if (isCloudKvEnabled()) {
    try {
      const remoteBase64 = await kvGetString(`astronomy:photo:${id}`);
      if (remoteBase64) {
        const photo = Buffer.from(remoteBase64, "base64");
        return new Response(new Uint8Array(photo), {
          status: 200,
          headers: {
            "Content-Type": mimeType,
            "Cache-Control": "no-store",
          },
        });
      }
    } catch {
      // Fallback to local/tmp file
    }
  }

  const candidatePaths = [
    path.join(getProfilePhotoDir(), `${id}.${extension}`),
    path.join(process.cwd(), "data", "profile-photos", `${id}.${extension}`),
  ];

  for (const candidate of candidatePaths) {
    try {
      const photo = await fsp.readFile(candidate);
      return new Response(new Uint8Array(photo), {
        status: 200,
        headers: {
          "Content-Type": mimeType,
          "Cache-Control": "no-store",
        },
      });
    } catch {
      // Try next fallback path
    }
  }

  return jsonResponse(404, { error: "File foto profil tidak ditemukan." });
}
