import fsp from "node:fs/promises";
import path from "node:path";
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
import { isCloudKvEnabled, kvDelete } from "@/lib/cloud-kv";
import { getAccountProgressDir, getProfilePhotoDir, jsonResponse } from "@/lib/storage";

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
      moderation = {
        type: "ban",
        permanent: false,
        until: Date.now() + clampedMs,
        reason: rawReason || undefined,
        by: authenticated.user.name,
        createdAt: Date.now(),
      };
      summary = `di-banned selama ${formatDurationRemaining(clampedMs)}`;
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
      const targetPhotoExt = typeof target.photo === "string" ? target.photo : "";

      if (action === "unban") {
        target.moderation = null;
        if (store.deletedAccounts && store.deletedAccounts[targetId]) {
          delete store.deletedAccounts[targetId];
        }
      } else if (action === "ban" && moderation?.permanent) {
        delete store.users[targetId];
        if (!store.deletedAccounts || typeof store.deletedAccounts !== "object") {
          store.deletedAccounts = {};
        }
        store.deletedAccounts[targetId] = {
          deletedAt: Date.now(),
          reason: moderation.reason,
          by: authenticated.user.name,
        };
        for (const [sessionKey, session] of Object.entries(store.sessions)) {
          if (session && session.user_id === targetId) {
            delete store.sessions[sessionKey];
          }
        }
        await fsp.unlink(path.join(getAccountProgressDir(), `${targetId}.json`)).catch(() => {});
        if (targetPhotoExt) {
          await fsp.unlink(path.join(getProfilePhotoDir(), `${targetId}.${targetPhotoExt}`)).catch(() => {});
        }
        if (isCloudKvEnabled()) {
          await kvDelete(`astronomy:photo:${targetId}`).catch(() => {});
          await kvDelete(`astronomy:progress:${targetId}`).catch(() => {});
        }
      } else {
        target.moderation = moderation;
        for (const [sessionKey, session] of Object.entries(store.sessions)) {
          if (session && session.user_id === targetId) {
            delete store.sessions[sessionKey];
          }
        }
      }

      await writeAccountStore(store);
      const isDeleted = action === "ban" && Boolean(moderation?.permanent);
      return {
        status: 200 as const,
        deleted: isDeleted,
        member: {
          id: targetId,
          name: targetName,
          username: targetUsername,
          moderation: isDeleted ? moderation : (target.moderation ?? null),
        },
      };
    });

    if (result.status !== 200) {
      return jsonResponse(result.status, { error: result.error });
    }
    return jsonResponse(200, {
      ok: true,
      deleted: result.deleted,
      member: result.member,
      message: result.deleted
        ? `Akun ${result.member.name} di-banned selamanya dan berhasil dihapus dari Astronomy.`
        : action === "unban"
          ? `${result.member.name} berhasil di-unban dan bisa masuk kembali.`
          : `${result.member.name} berhasil ${summary}.`,
    });
  } catch (error) {
    return jsonResponse(500, {
      error: error instanceof Error ? error.message : String(error),
    });
  }
}
