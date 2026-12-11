import {
  getAuthenticatedUser,
  isOwnerAccount,
  isSameOrigin,
  isValidHexId,
  readAccountStore,
  readJsonBody,
  withAccountLock,
  writeAccountStore,
  type UserRole,
} from "@/lib/auth";
import { jsonResponse } from "@/lib/storage";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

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
  if (authenticated.user.role !== "admin") {
    return jsonResponse(403, { error: "Akses ditolak. Hanya Admin yang dapat mengubah tingkatan akun." });
  }

  const parsed = await readJsonBody(request, 4096);
  if ("errorResponse" in parsed) {
    return parsed.errorResponse;
  }

  const targetId = parsed.body.userId;
  const nextRole = parsed.body.role;
  if (!isValidHexId(targetId) && (typeof targetId !== "string" || !/^[a-f0-9]{32,64}$/.test(targetId))) {
    return jsonResponse(400, { error: "ID akun tidak valid." });
  }
  if (nextRole !== "admin" && nextRole !== "member") {
    return jsonResponse(400, { error: "Tingkatan harus admin atau member." });
  }

  try {
    const result = await withAccountLock(async () => {
      const store = await readAccountStore();
      const target = store.users[targetId];
      if (!target || typeof target !== "object") {
        return { status: 404 as const, error: "Akun tidak ditemukan." };
      }
      if (isOwnerAccount(target.username, target.email) && nextRole !== "admin") {
        return {
          status: 403 as const,
          error: "Akun Owner utama tidak dapat diturunkan menjadi Member.",
        };
      }
      target.role = nextRole as UserRole;
      await writeAccountStore(store);
      return {
        status: 200 as const,
        member: {
          id: targetId,
          name: target.name,
          username: target.username || target.email || targetId,
          role: target.role,
          isOwner: isOwnerAccount(target.username, target.email),
        },
      };
    });

    if (result.status !== 200) {
      return jsonResponse(result.status, { error: result.error });
    }
    return jsonResponse(200, { ok: true, member: result.member });
  } catch (error) {
    return jsonResponse(500, {
      error: error instanceof Error ? error.message : String(error),
    });
  }
}
