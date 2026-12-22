import {
  getActiveModeration,
  getAuthenticatedUser,
  isOwnerAccount,
  readAccountStore,
  resolveUserRole,
  withAccountLock,
} from "@/lib/auth";
import { getCloudKvStatus, isCloudKvEnabled } from "@/lib/cloud-kv";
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
      const entries = Object.entries(store.users).filter(([, user]) => user && typeof user === "object");
      if (!store.users[authenticated.userId]) {
        entries.push([authenticated.userId, authenticated.user]);
      }
      return entries
        .map(([id, user]) => {
          const isSelf = id === authenticated.userId;
          const username =
            typeof user.username === "string" && user.username
              ? user.username
              : typeof user.email === "string" && user.email
                ? user.email
                : isSelf && authenticated.user.username
                  ? authenticated.user.username
                  : id;
          const name = isSelf
            ? authenticated.user.name || (typeof user.name === "string" && user.name ? user.name : username)
            : typeof user.name === "string" && user.name
              ? user.name
              : username;
          const role = isSelf ? authenticated.user.role : resolveUserRole(user);
          const isOwner = isSelf ? authenticated.user.isOwner : isOwnerAccount(user.username, user.email);
          const effectivePhoto = isSelf ? (authenticated.user.photo ?? user.photo) : user.photo;
          const hasPhoto = typeof effectivePhoto === "string" && Boolean(effectivePhoto);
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
            lastLoginAt: typeof user.lastLoginAt === "number" ? user.lastLoginAt : null,
          };
        })
        .sort((a, b) => {
          if (a.isOwner !== b.isOwner) return a.isOwner ? -1 : 1;
          if (a.role !== b.role) return a.role === "admin" ? -1 : 1;
          return a.name.localeCompare(b.name, "id");
        });
    });

    const kvStatus = getCloudKvStatus();
    return jsonResponse(200, {
      members,
      cloudDb: isCloudKvEnabled(),
      cloudDbSource: kvStatus.source,
    });
  } catch (error) {
    return jsonResponse(500, {
      error: error instanceof Error ? error.message : String(error),
    });
  }
}
