import fsp from "node:fs/promises";
import path from "node:path";
import { isCloudKvEnabled, kvGetJson, kvSetJson } from "./cloud-kv";
import { createMutex, getAccountProgressDir, getGuestProgressPath, writeJsonAtomic } from "./storage";

export const MAX_GAME_LEVELS = 30;
export const QUESTIONS_PER_LEVEL = 15;

export interface DiscountVoucher {
  code: string;
  percent: number;
  expiresAt: number;
}

export interface SavedProgress {
  progressVersion: number;
  xp: number;
  coins: number;
  stars: number;
  lives: number;
  livesDate: string;
  completed: number[];
  questionRewards: string[];
  discoveries: string[];
  achievements: string[];
  dailyDate: string;
  dailyDone: boolean;
  dailyStreak: number;
  lastDailyDate: string;
  streakClaimDate?: string;
  redeemedCodes?: string[];
  discountVouchers?: DiscountVoucher[];
  activeVoucherCode?: string;
  activeVoucher?: DiscountVoucher | null;
  updatedAt?: number;
}

export const withProgressLock = createMutex();

export function isValidQuestionReward(value: unknown): value is string {
  if (typeof value !== "string" || value.length > 5 || !/^[0-9]+:[0-9]+$/.test(value)) {
    return false;
  }
  const [levelStr, questionStr] = value.split(":");
  const level = Number(levelStr);
  const questionIndex = Number(questionStr);
  return (
    `${level}:${questionIndex}` === value &&
    level >= 1 &&
    level <= MAX_GAME_LEVELS &&
    questionIndex >= 0 &&
    questionIndex < QUESTIONS_PER_LEVEL
  );
}

export function validateProgressPayload(
  progress: Record<string, unknown>
): { data: SavedProgress } | { error: string } {
  for (const field of ["xp", "coins", "stars"] as const) {
    const value = progress[field];
    if (typeof value !== "number" || !Number.isInteger(value) || value < 0) {
      return { error: `Nilai ${field} tidak valid.` };
    }
  }

  const dailyStreak = progress.dailyStreak ?? 0;
  const lastDailyDate = progress.lastDailyDate ?? "";
  const lives = progress.lives ?? 5;
  const livesDate = progress.livesDate ?? "";
  const progressVersion = progress.progressVersion ?? 1;
  const completed = progress.completed;
  const questionRewards = progress.questionRewards ?? [];
  const discoveries = progress.discoveries;
  const achievements = progress.achievements;
  const dailyDate = progress.dailyDate ?? "";
  const dailyDone = progress.dailyDone ?? false;
  const streakClaimDate = progress.streakClaimDate ?? "";
  const redeemedCodes = progress.redeemedCodes ?? [];
  const discountVouchers = progress.discountVouchers ?? [];
  const activeVoucherCode = progress.activeVoucherCode ?? "";
  const activeVoucher = progress.activeVoucher ?? null;
  const updatedAt = progress.updatedAt ?? 0;

  const isValidVoucher = (v: unknown): v is DiscountVoucher =>
    Boolean(
      v &&
        typeof v === "object" &&
        typeof (v as DiscountVoucher).code === "string" &&
        (v as DiscountVoucher).code.length <= 40 &&
        typeof (v as DiscountVoucher).percent === "number" &&
        Number.isInteger((v as DiscountVoucher).percent) &&
        (v as DiscountVoucher).percent >= 1 &&
        (v as DiscountVoucher).percent <= 100 &&
        typeof (v as DiscountVoucher).expiresAt === "number" &&
        Number.isFinite((v as DiscountVoucher).expiresAt)
    );

  if (
    !Array.isArray(completed) ||
    completed.some(
      (level) => typeof level !== "number" || !Number.isInteger(level) || level < 1 || level > MAX_GAME_LEVELS
    ) ||
    !Array.isArray(questionRewards) ||
    questionRewards.length > MAX_GAME_LEVELS * QUESTIONS_PER_LEVEL ||
    questionRewards.some((item) => !isValidQuestionReward(item)) ||
    !Array.isArray(discoveries) ||
    discoveries.some((item) => typeof item !== "string" || item.length > 80) ||
    !Array.isArray(achievements) ||
    achievements.some((item) => typeof item !== "string" || item.length > 80) ||
    typeof progressVersion !== "number" ||
    !Number.isInteger(progressVersion) ||
    (progressVersion !== 1 && progressVersion !== 2) ||
    typeof dailyDate !== "string" ||
    typeof dailyDone !== "boolean" ||
    typeof dailyStreak !== "number" ||
    !Number.isInteger(dailyStreak) ||
    dailyStreak < 0 ||
    dailyStreak > 36500 ||
    typeof lastDailyDate !== "string" ||
    lastDailyDate.length > 10 ||
    typeof lives !== "number" ||
    !Number.isInteger(lives) ||
    lives < 0 ||
    lives > 99 ||
    typeof livesDate !== "string" ||
    livesDate.length > 10 ||
    typeof streakClaimDate !== "string" ||
    streakClaimDate.length > 10 ||
    !Array.isArray(redeemedCodes) ||
    redeemedCodes.length > 200 ||
    redeemedCodes.some((code) => typeof code !== "string" || code.length > 40) ||
    !Array.isArray(discountVouchers) ||
    discountVouchers.length > 200 ||
    discountVouchers.some((v) => !isValidVoucher(v)) ||
    typeof activeVoucherCode !== "string" ||
    activeVoucherCode.length > 40 ||
    (activeVoucher !== null && !isValidVoucher(activeVoucher)) ||
    typeof updatedAt !== "number" ||
    !Number.isFinite(updatedAt) ||
    updatedAt < 0
  ) {
    return { error: "Daftar progress atau tantangan harian tidak valid." };
  }

  return {
    data: {
      progressVersion,
      xp: progress.xp as number,
      coins: progress.coins as number,
      stars: progress.stars as number,
      lives,
      livesDate,
      completed: Array.from(new Set(completed as number[])).sort((a, b) => a - b),
      questionRewards: Array.from(new Set(questionRewards as string[])),
      discoveries: Array.from(new Set(discoveries as string[])),
      achievements: Array.from(new Set(achievements as string[])),
      dailyDate,
      dailyDone,
      dailyStreak,
      lastDailyDate,
      streakClaimDate,
      redeemedCodes: Array.from(new Set(redeemedCodes as string[])),
      discountVouchers: (discountVouchers as DiscountVoucher[]).map((v) => ({
        code: v.code,
        percent: v.percent,
        expiresAt: Math.floor(v.expiresAt),
      })),
      activeVoucherCode,
      activeVoucher: activeVoucher
        ? {
            code: activeVoucher.code,
            percent: activeVoucher.percent,
            expiresAt: Math.floor(activeVoucher.expiresAt),
          }
        : null,
      updatedAt: Math.floor(updatedAt),
    },
  };
}

function resolveProgressPath(accountId: string | null): string {
  return accountId
    ? path.join(getAccountProgressDir(), `${accountId}.json`)
    : getGuestProgressPath();
}

export async function readProgress(accountId: string | null): Promise<unknown> {
  const progressPath = resolveProgressPath(accountId);
  return withProgressLock(async () => {
    if (accountId && isCloudKvEnabled()) {
      try {
        const remote = await kvGetJson<unknown>(`astronomy:progress:${accountId}`);
        if (remote !== null) return remote;
      } catch {
        // Fallback to local/tmp
      }
    }
    try {
      const raw = await fsp.readFile(progressPath, "utf-8");
      return JSON.parse(raw);
    } catch (error) {
      if ((error as NodeJS.ErrnoException)?.code === "ENOENT") {
        return null;
      }
      throw new Error(
        `Progress tidak dapat dibaca: ${error instanceof Error ? error.message : String(error)}`
      );
    }
  });
}

export async function writeProgress(accountId: string | null, data: SavedProgress): Promise<void> {
  const progressPath = resolveProgressPath(accountId);
  await withProgressLock(async () => {
    if (accountId && isCloudKvEnabled()) {
      try {
        await kvSetJson(`astronomy:progress:${accountId}`, data);
      } catch {
        // Continue writing local/tmp fallback
      }
    }
    await writeJsonAtomic(progressPath, data);
  });
}
