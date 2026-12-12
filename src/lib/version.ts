const commitSha =
  process.env.VERCEL_GIT_COMMIT_SHA ||
  process.env.NEXT_PUBLIC_VERCEL_GIT_COMMIT_SHA ||
  process.env.VERCEL_DEPLOYMENT_ID ||
  "";

export const APP_VERSION = commitSha ? commitSha.slice(0, 8) : "2026.12.11-r1";
export const APP_RELEASE_NOTE = "Perpustakaan Buku baru: Quantum (Einstein, Bohr & the Great Debate) dan The Cosmos (Astronomy in the New Millennium) — bisa dibaca offline!";
