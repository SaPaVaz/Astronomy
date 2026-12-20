import {
  formatDurationRemaining,
  getAuthenticatedUser,
  isOwnerAccount,
  isSameOrigin,
  readAccountStore,
  readJsonBody,
  resolveUserRole,
  withAccountLock,
  writeAccountStore,
  type ModerationStatus,
} from "@/lib/auth";
import { jsonResponse } from "@/lib/storage";

const KICK_DURATION_MS = 2 * 60 * 1000;
const MAX_BAN_DURATION_MS = 100 * 365 * 24 * 60 * 60 * 1000;

function parseNonNegativeInt(value: unknown, max: number): number {
  if (value === undefined || value === null || value === "") return 0;
  const num = Number(value);
  if (!Number.isFinite(num) || num < 0) return 0;
  return Math.min(max, Math.floor(num));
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
  if (authenticated.user.role !== "admin") {
    return jsonResponse(403, { error: "Akses ditolak. Hanya Admin yang dapat melakukan Kick/Ban." });
  }

  const parsed = await readJsonBody(request, 8192);
  if ("errorResponse" in parsed) {
    return parsed.errorResponse;
  }

  const targetId = parsed.body.userId;
  const action = parsed.body.action;
  if (typeof targetId !== "string" || !/^[a-f0-9]{32,64}$/.test(targetId)) {
    return jsonResponse(400, { error: "ID akun tidak valid." });
  }
  if (action !== "kick" && action !== "ban" && action !== "unban") {
    return jsonResponse(400, { error: "Aksi harus kick, ban, atau unban." });
  }
  if (targetId === authenticated.userId && action !== "unban") {
    return jsonResponse(400, { error: "Kamu tidak dapat kick atau ban akunmu sendiri." });
  }

  const rawReason = typeof parsed.body.reason === "string" ? parsed.body.reason.trim().slice(0, 140) : "";

  let moderation: ModerationStatus | null = null;
  let summary = "";

  if (action === "kick") {
    moderation = {
      type: "kick",
      permanent: false,
      until: Date.now() + KICK_DURATION_MS,
      durationLabel: "2 menit",
      reason: rawReason || undefined,
      by: authenticated.user.name,
      createdAt: Date.now(),
    };
    summary = "di-kick selama 2 menit";
  } else if (action === "ban") {
    const permanent = parsed.body.permanent === true;
    if (permanent) {
      moderation = {
        type: "ban",
        permanent: true,
        until: null,
        reason: rawReason || undefined,
        by: authenticated.user.name,
        createdAt: Date.now(),
      };
      summary = "di-banned selamanya";
    } else {
      const days = parseNonNegativeInt(parsed.body.days, 36500);
      const hours = parseNonNegativeInt(parsed.body.hours, 87600);
      const minutes = parseNonNegativeInt(parsed.body.minutes, 525600);
      const seconds = parseNonNegativeInt(parsed.body.seconds, 86400);
      const totalMs = (((days * 24 + hours) * 60 + minutes) * 60 + seconds) * 1000;
      if (totalMs < 1000) {
        return jsonResponse(400, {
          error: "Pilih durasi ban minimal 1 detik atau centang Banned Selamanya.",
        });
      }
      const clampedMs = Math.min(totalMs, MAX_BAN_DURATION_MS);
      const durationLabel = formatDurationRemaining(clampedMs);
      moderation = {
        type: "ban",
        permanent: false,
        until: Date.now() + clampedMs,
        durationLabel,
        reason: rawReason || undefined,
        by: authenticated.user.name,
        createdAt: Date.now(),
      };
      summary = `di-banned selama ${durationLabel}`;
    }
  }

  try {
    const result = await withAccountLock(async () => {
      const store = await readAccountStore();
      const target = store.users[targetId];
      if (!target || typeof target !== "object") {
        return { status: 404 as const, error: "Akun tidak ditemukan." };
      }
      if (isOwnerAccount(target.username, target.email) && action !== "unban") {
        return {
          status: 403 as const,
          error: "Akun Owner utama tidak dapat di-kick atau di-banned.",
        };
      }
      if (!authenticated.user.isOwner && resolveUserRole(target) === "admin" && action !== "unban") {
        return {
          status: 403 as const,
          error: "Hanya Owner utama yang dapat melakukan kick atau ban terhadap sesama Admin.",
        };
      }

      const targetName = target.name || target.username || targetId;
      const targetUsername = target.username || target.email || targetId;

      if (action === "unban") {
        target.moderation = null;
        target.unbannedAt = Date.now();
        if (store.deletedAccounts && store.deletedAccounts[targetId]) {
          delete store.deletedAccounts[targetId];
        }
      } else {
        target.moderation = moderation;
        target.unbannedAt = null;
        if (store.deletedAccounts && store.deletedAccounts[targetId]) {
          delete store.deletedAccounts[targetId];
        }
      }

      await writeAccountStore(store);
      return {
        status: 200 as const,
        deleted: false,
        member: {
          id: targetId,
          name: targetName,
          username: targetUsername,
          moderation: target.moderation ?? null,
        },
      };
    });

    if (result.status !== 200) {
      return jsonResponse(result.status, { error: result.error });
    }
    return jsonResponse(200, {
      ok: true,
      deleted: false,
      member: result.member,
      message:
        action === "unban"
          ? `${result.member.name} berhasil di-unban dan sekarang bisa membuka website kembali.`
          : `${result.member.name} berhasil ${summary} (tidak bisa membuka website sampai waktu habis atau di-unban).`,
    });
  } catch (error) {
    return jsonResponse(500, {
      error: error instanceof Error ? error.message : String(error),
    });
  }
}
