const commitSha =
  process.env.VERCEL_GIT_COMMIT_SHA ||
  process.env.NEXT_PUBLIC_VERCEL_GIT_COMMIT_SHA ||
  process.env.VERCEL_DEPLOYMENT_ID ||
  "";

export const APP_VERSION = commitSha ? commitSha.slice(0, 8) : "2026.12.19-r1";
export const APP_RELEASE_NOTE = "Panduan Astronomi: tambah Blackbody & Hukum Wien, Spektroskopi & Garis Fraunhofer, Doppler Relativistik & Redshift, serta Proyek Stellar Spectrum Analyzer (data asli SDSS DR17)!";
