import {
  getActiveModeration,
  getAuthenticatedUser,
  isOwnerAccount,
  readAccountStore,
  resolveUserRole,
  withAccountLock,
} from "@/lib/auth";
import { isCloudKvEnabled } from "@/lib/cloud-kv";
import { jsonResponse } from "@/lib/storage";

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
  if (authenticated.user.role !== "admin") {
    return jsonResponse(403, { error: "Akses ditolak. Fitur ini khusus Admin." });
  }

  try {
    const members = await withAccountLock(async () => {
      const store = await readAccountStore();
      return Object.entries(store.users)
        .filter(([, user]) => user && typeof user === "object")
        .map(([id, user]) => {
          const username =
            typeof user.username === "string" && user.username
              ? user.username
              : typeof user.email === "string" && user.email
                ? user.email
                : id;
          const name = typeof user.name === "string" && user.name ? user.name : username;
          const role = resolveUserRole(user);
          const isOwner = isOwnerAccount(user.username, user.email);
          const hasPhoto = typeof user.photo === "string" && Boolean(user.photo);
          const moderation = getActiveModeration(user);
          return {
            id,
            name,
            username,
            role,
            isOwner,
            hasPhoto,
            photoUrl: hasPhoto ? `/api/admin/members/${encodeURIComponent(id)}/photo` : null,
            moderation,
          };
        })
        .sort((a, b) => {
          if (a.isOwner !== b.isOwner) return a.isOwner ? -1 : 1;
          if (a.role !== b.role) return a.role === "admin" ? -1 : 1;
          return a.name.localeCompare(b.name, "id");
        });
    });

    return jsonResponse(200, { members, cloudDb: isCloudKvEnabled() });
  } catch (error) {
    return jsonResponse(500, {
      error: error instanceof Error ? error.message : String(error),
    });
  }
}
