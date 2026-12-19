export interface SdssSpecMetadata {
  plate: number;
  mjd: number;
  fiberid: number;
  run2d: string;
  survey: string;
  specClass: string;
  subclass: string;
  z: number;
  zErr: number;
  ra: number;
  dec: number;
  snMedian: number;
}

export interface SdssSpectrumPoint {
  wavelength: number; // Angstrom
  flux: number; // 1e-17 erg/cm^2/s/A
  model: number;
}

export interface SdssAnalysisResult {
  metadata: SdssSpecMetadata;
  fitsUrl: string;
  skyServerUrl: string;
  totalPixels: number;
  wavelengthMin: number;
  wavelengthMax: number;
  analysis: {
    blackbodyTempK: number;
    wienPeakAngstrom: number;
    fluxPeakAngstrom: number;
    spectralHint: string;
    betaRelativistic: number;
    velocityRelKmS: number;
    velocityClassicKmS: number;
  };
  points: SdssSpectrumPoint[];
}

const SPEED_OF_LIGHT_KMS = 299792.458;
const WIEN_B_ANGSTROM_K = 2.897771955e7;
const HC_OVER_K_ANGSTROM_K = 1.438776877e8;

function parseHeaderCardValue(card: string): string {
  const eqIdx = card.indexOf("=");
  if (eqIdx === -1) return "";
  let raw = card.slice(eqIdx + 1).trim();
  if (raw.startsWith("'")) {
    const endQuote = raw.indexOf("'", 1);
    return endQuote === -1 ? raw.slice(1).trim() : raw.slice(1, endQuote).trim();
  }
  const slashIdx = raw.indexOf("/");
  if (slashIdx !== -1) raw = raw.slice(0, slashIdx);
  return raw.trim();
}

function tformByteSize(tform: string): number {
  const cleaned = tform.trim().toUpperCase();
  const match = /^(\d*)([A-Z])/.exec(cleaned);
  if (!match) return 0;
  const repeat = match[1] ? Number(match[1]) : 1;
  const sizes: Record<string, number> = {
    L: 1,
    B: 1,
    A: 1,
    I: 2,
    J: 4,
    K: 8,
    E: 4,
    D: 8,
    C: 8,
    M: 16,
  };
  return repeat * (sizes[match[2]] ?? 0);
}

export function parseSdssCoaddFits(buffer: Buffer): SdssSpectrumPoint[] {
  let offset = 0;

  while (offset + 2880 <= buffer.length) {
    const header = new Map<string, string>();
    let endFound = false;

    while (!endFound && offset + 2880 <= buffer.length) {
      for (let i = 0; i < 36; i++) {
        const card = buffer
          .subarray(offset + i * 80, offset + (i + 1) * 80)
          .toString("ascii");
        const keyword = card.slice(0, 8).trim();
        if (keyword === "END") {
          endFound = true;
          break;
        }
        if (keyword && card[8] === "=") {
          header.set(keyword, parseHeaderCardValue(card));
        }
      }
      offset += 2880;
    }

    const bitpix = Number(header.get("BITPIX") ?? 0);
    const naxis = Number(header.get("NAXIS") ?? 0);
    const naxis1 = Number(header.get("NAXIS1") ?? 0);
    const naxis2 = Number(header.get("NAXIS2") ?? 1);
    const pcount = Number(header.get("PCOUNT") ?? 0);
    const gcount = Number(header.get("GCOUNT") ?? 1);
    const extname = (header.get("EXTNAME") ?? "").toUpperCase();

    const dataStart = offset;
    const dataBytes =
      naxis === 0
        ? 0
        : (Math.abs(bitpix) / 8) * gcount * (pcount + naxis1 * naxis2);

    if (extname === "COADD" && naxis === 2 && naxis1 > 0 && naxis2 > 0) {
      const tfields = Number(header.get("TFIELDS") ?? 0);
      const colOffsets = new Map<string, number>();
      let runningOffset = 0;

      for (let col = 1; col <= tfields; col++) {
        const name = (header.get(`TTYPE${col}`) ?? "").toLowerCase();
        const tform = (header.get(`TFORM${col}`) ?? "").toUpperCase();
        if (name) colOffsets.set(name, runningOffset);
        runningOffset += tformByteSize(tform);
      }

      const fluxOff = colOffsets.get("flux");
      const loglamOff = colOffsets.get("loglam");
      const modelOff = colOffsets.get("model");
      const ivarOff = colOffsets.get("ivar");

      if (fluxOff === undefined || loglamOff === undefined) {
        throw new Error("Kolom flux/loglam tidak ditemukan pada HDU COADD FITS.");
      }

      const points: SdssSpectrumPoint[] = [];
      for (let row = 0; row < naxis2; row++) {
        const rowStart = dataStart + row * naxis1;
        if (rowStart + naxis1 > buffer.length) break;

        const flux = buffer.readFloatBE(rowStart + fluxOff);
        const loglam = buffer.readFloatBE(rowStart + loglamOff);
        const model =
          modelOff !== undefined ? buffer.readFloatBE(rowStart + modelOff) : flux;
        const ivar =
          ivarOff !== undefined ? buffer.readFloatBE(rowStart + ivarOff) : 1;

        if (
          !Number.isFinite(flux) ||
          !Number.isFinite(loglam) ||
          loglam < 3.4 ||
          loglam > 4.2 ||
          ivar <= 0
        ) {
          continue;
        }

        points.push({
          wavelength: Math.round(Math.pow(10, loglam) * 100) / 100,
          flux: Math.round(flux * 1000) / 1000,
          model: Number.isFinite(model) ? Math.round(model * 1000) / 1000 : flux,
        });
      }
      return points;
    }

    offset += Math.ceil(dataBytes / 2880) * 2880;
  }

  throw new Error("HDU COADD tidak ditemukan pada file FITS SDSS.");
}

export function planckRelative(wavelengthAngstrom: number, tempK: number): number {
  const x = HC_OVER_K_ANGSTROM_K / (wavelengthAngstrom * tempK);
  if (x > 700) return 0;
  const denom = Math.exp(x) - 1;
  if (denom <= 0 || !Number.isFinite(denom)) return 0;
  return 1 / (Math.pow(wavelengthAngstrom / 5000, 5) * denom);
}

export function estimateBlackbodyTemperature(
  points: SdssSpectrumPoint[],
  z: number
): { tempK: number; wienPeakAngstrom: number; fluxPeakAngstrom: number } {
  const restFactor = 1 + (Number.isFinite(z) && z > -0.5 && z < 5 ? z : 0);
  const valid = points
    .map((p) => ({
      wl: p.wavelength / restFactor,
      val: p.model > 0 ? p.model : p.flux,
    }))
    .filter((p) => p.wl >= 3800 && p.wl <= 9000 && p.val > 0);

  if (valid.length < 20) {
    return { tempK: 5778, wienPeakAngstrom: 5015, fluxPeakAngstrom: 5015 };
  }

  const binCount = 40;
  const wlMin = valid[0].wl;
  const wlMax = valid[valid.length - 1].wl;
  const step = (wlMax - wlMin) / binCount;
  const bins: Array<{ wl: number; val: number }> = [];

  for (let b = 0; b < binCount; b++) {
    const lo = wlMin + b * step;
    const hi = lo + step;
    const bucket = valid
      .filter((p) => p.wl >= lo && p.wl < hi)
      .map((p) => p.val)
      .sort((a, c) => a - c);
    if (bucket.length === 0) continue;
    const p75 = bucket[Math.min(bucket.length - 1, Math.floor(bucket.length * 0.75))];
    if (p75 > 0) bins.push({ wl: lo + step / 2, val: p75 });
  }

  if (bins.length < 6) {
    return { tempK: 5778, wienPeakAngstrom: 5015, fluxPeakAngstrom: 5015 };
  }

  let peakBin = bins[0];
  for (const bin of bins) {
    if (bin.val > peakBin.val) peakBin = bin;
  }

  let bestTemp = 5800;
  let bestErr = Number.POSITIVE_INFINITY;

  const evaluateTemp = (temp: number) => {
    let dot = 0;
    let norm = 0;
    const curve = bins.map((b) => planckRelative(b.wl, temp));
    for (let i = 0; i < bins.length; i++) {
      dot += bins[i].val * curve[i];
      norm += curve[i] * curve[i];
    }
    if (norm <= 0) return Number.POSITIVE_INFINITY;
    const scale = dot / norm;
    let err = 0;
    for (let i = 0; i < bins.length; i++) {
      const diff = bins[i].val - scale * curve[i];
      err += diff * diff;
    }
    return err;
  };

  for (let t = 2400; t <= 26000; t += 200) {
    const err = evaluateTemp(t);
    if (err < bestErr) {
      bestErr = err;
      bestTemp = t;
    }
  }

  const loT = Math.max(2200, bestTemp - 250);
  const hiT = Math.min(30000, bestTemp + 250);
  for (let t = loT; t <= hiT; t += 25) {
    const err = evaluateTemp(t);
    if (err < bestErr) {
      bestErr = err;
      bestTemp = t;
    }
  }

  return {
    tempK: Math.round(bestTemp),
    wienPeakAngstrom: Math.round(WIEN_B_ANGSTROM_K / bestTemp),
    fluxPeakAngstrom: Math.round(peakBin.wl),
  };
}

export function spectralClassFromTemp(tempK: number): string {
  if (tempK >= 25000) return "Kelas O/B (Biru sangat panas)";
  if (tempK >= 10000) return "Kelas B (Biru-putih panas)";
  if (tempK >= 7500) return "Kelas A (Putih-biru, garis Balmer kuat)";
  if (tempK >= 6000) return "Kelas F (Putih-kuning)";
  if (tempK >= 5200) return "Kelas G (Kuning mirip Matahari)";
  if (tempK >= 3800) return "Kelas K (Oranye hangat)";
  return "Kelas M (Merah dingin)";
}

export function downsampleSpectrum(
  points: SdssSpectrumPoint[],
  targetCount = 720
): SdssSpectrumPoint[] {
  if (points.length <= targetCount) return points;
  const binSize = points.length / targetCount;
  const out: SdssSpectrumPoint[] = [];
  for (let i = 0; i < targetCount; i++) {
    const start = Math.floor(i * binSize);
    const end = Math.max(start + 1, Math.floor((i + 1) * binSize));
    let wlSum = 0;
    let fluxSum = 0;
    let modelSum = 0;
    const count = Math.min(end, points.length) - start;
    for (let j = start; j < start + count; j++) {
      wlSum += points[j].wavelength;
      fluxSum += points[j].flux;
      modelSum += points[j].model;
    }
    out.push({
      wavelength: Math.round((wlSum / count) * 100) / 100,
      flux: Math.round((fluxSum / count) * 1000) / 1000,
      model: Math.round((modelSum / count) * 1000) / 1000,
    });
  }
  return out;
}

export function computeRelativisticDoppler(z: number) {
  const onePlusZ = 1 + z;
  const onePlusZSq = onePlusZ * onePlusZ;
  const beta = (onePlusZSq - 1) / (onePlusZSq + 1);
  return {
    beta,
    velocityRelKmS: Math.round(beta * SPEED_OF_LIGHT_KMS * 100) / 100,
    velocityClassicKmS: Math.round(z * SPEED_OF_LIGHT_KMS * 100) / 100,
  };
}

export async function fetchSdssSpectrum(
  plate: number,
  mjd: number,
  fiberid: number
): Promise<SdssAnalysisResult> {
  const sql = `SELECT TOP 1 plate,mjd,fiberid,run2d,survey,class,subclass,z,zErr,ra,dec,snMedian FROM SpecObj WHERE plate=${plate} AND mjd=${mjd} AND fiberid=${fiberid}`;
  const sqlUrl = `https://skyserver.sdss.org/dr17/SkyServerWS/SearchTools/SqlSearch?cmd=${encodeURIComponent(sql)}&format=json`;

  const metaRes = await fetch(sqlUrl, {
    headers: { "User-Agent": "AstronomyProject-NextJS/1.0" },
    signal: AbortSignal.timeout(15000),
  });
  if (!metaRes.ok) {
    throw new Error(`SDSS SkyServer merespons HTTP ${metaRes.status}.`);
  }

  const metaJson = (await metaRes.json()) as Array<{
    Rows?: Array<Record<string, unknown>>;
  }>;
  const row = metaJson?.[0]?.Rows?.[0];
  if (!row) {
    throw new Error(
      `Spektrum SDSS untuk plate=${plate}, mjd=${mjd}, fiberid=${fiberid} tidak ditemukan di DR17.`
    );
  }

  const metadata: SdssSpecMetadata = {
    plate: Number(row.plate),
    mjd: Number(row.mjd),
    fiberid: Number(row.fiberid),
    run2d: String(row.run2d ?? "").trim(),
    survey: String(row.survey ?? "sdss").trim().toLowerCase(),
    specClass: String(row.class ?? "UNKNOWN").trim(),
    subclass: String(row.subclass ?? "").trim(),
    z: Number(row.z ?? 0),
    zErr: Number(row.zErr ?? 0),
    ra: Number(row.ra ?? 0),
    dec: Number(row.dec ?? 0),
    snMedian: Number(row.snMedian ?? 0),
  };

  const plateStr = String(metadata.plate).padStart(4, "0");
  const fiberStr = String(metadata.fiberid).padStart(4, "0");
  const primaryTree =
    metadata.survey === "boss" ||
    metadata.survey === "eboss" ||
    metadata.run2d.startsWith("v5_")
      ? "eboss"
      : "sdss";
  const secondaryTree = primaryTree === "eboss" ? "sdss" : "eboss";

  const candidateUrls = [
    `https://data.sdss.org/sas/dr17/${primaryTree}/spectro/redux/${encodeURIComponent(metadata.run2d)}/spectra/lite/${plateStr}/spec-${plateStr}-${metadata.mjd}-${fiberStr}.fits`,
    `https://data.sdss.org/sas/dr17/${secondaryTree}/spectro/redux/${encodeURIComponent(metadata.run2d)}/spectra/lite/${plateStr}/spec-${plateStr}-${metadata.mjd}-${fiberStr}.fits`,
  ];

  let fitsBuffer: Buffer | null = null;
  let fitsUrl = candidateUrls[0];

  for (const url of candidateUrls) {
    const fitsRes = await fetch(url, {
      headers: { "User-Agent": "AstronomyProject-NextJS/1.0" },
      signal: AbortSignal.timeout(20000),
    });
    if (fitsRes.ok) {
      fitsBuffer = Buffer.from(await fitsRes.arrayBuffer());
      fitsUrl = url;
      break;
    }
  }

  if (!fitsBuffer) {
    throw new Error(
      `File FITS SDSS tidak tersedia di SAS DR17 untuk plate=${plate}, mjd=${mjd}, fiberid=${fiberid}.`
    );
  }

  const fullPoints = parseSdssCoaddFits(fitsBuffer);
  if (fullPoints.length === 0) {
    throw new Error("File FITS SDSS tidak memiliki piksel spektrum yang valid.");
  }

  const bb = estimateBlackbodyTemperature(fullPoints, metadata.z);
  const doppler = computeRelativisticDoppler(metadata.z);
  const sampled = downsampleSpectrum(fullPoints, 750);

  return {
    metadata,
    fitsUrl,
    skyServerUrl: `https://skyserver.sdss.org/dr17/VisualTools/quickobj?plate=${metadata.plate}&mjd=${metadata.mjd}&fiber=${metadata.fiberid}`,
    totalPixels: fullPoints.length,
    wavelengthMin: fullPoints[0].wavelength,
    wavelengthMax: fullPoints[fullPoints.length - 1].wavelength,
    analysis: {
      blackbodyTempK: bb.tempK,
      wienPeakAngstrom: bb.wienPeakAngstrom,
      fluxPeakAngstrom: bb.fluxPeakAngstrom,
      spectralHint: spectralClassFromTemp(bb.tempK),
      betaRelativistic: Math.round(doppler.beta * 1e6) / 1e6,
      velocityRelKmS: doppler.velocityRelKmS,
      velocityClassicKmS: doppler.velocityClassicKmS,
    },
    points: sampled,
  };
}
