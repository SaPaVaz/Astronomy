const commitSha =
  process.env.VERCEL_GIT_COMMIT_SHA ||
  process.env.NEXT_PUBLIC_VERCEL_GIT_COMMIT_SHA ||
  process.env.VERCEL_DEPLOYMENT_ID ||
  "";

export const APP_VERSION = commitSha ? commitSha.slice(0, 8) : "2026.12.19-r2";
export const APP_RELEASE_NOTE = "Halaman baru Universitas Astronomi Sedunia (/universities) + bahasa lebih ringan di Panduan Astronomi & SDSS Spectrum Analyzer!";
