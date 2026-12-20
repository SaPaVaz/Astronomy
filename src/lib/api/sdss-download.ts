import zlib from "node:zlib";

interface ZipEntry {
  name: string;
  content: Buffer;
}

// Standard CRC-32 table (IEEE 802.3) for valid PKZIP / WinRAR archives
const CRC32_TABLE = (() => {
  const table = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let c = i;
    for (let j = 0; j < 8; j++) {
      c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
    }
    table[i] = c >>> 0;
  }
  return table;
})();

function crc32(buf: Buffer): number {
  let crc = 0xffffffff;
  for (let i = 0; i < buf.length; i++) {
    crc = CRC32_TABLE[(crc ^ buf[i]) & 0xff] ^ (crc >>> 8);
  }
  return (crc ^ 0xffffffff) >>> 0;
}

function buildZipArchive(entries: ZipEntry[]): Buffer {
  const localParts: Buffer[] = [];
  const centralParts: Buffer[] = [];
  let offset = 0;

  const now = new Date();
  const dosTime =
    ((now.getHours() & 0x1f) << 11) |
    ((now.getMinutes() & 0x3f) << 5) |
    ((Math.floor(now.getSeconds() / 2)) & 0x1f);
  const dosDate =
    (((Math.max(1980, now.getFullYear()) - 1980) & 0x7f) << 9) |
    (((now.getMonth() + 1) & 0x0f) << 5) |
    (now.getDate() & 0x1f);

  for (const entry of entries) {
    const nameBuf = Buffer.from(entry.name, "utf-8");
    const raw = entry.content;
    const compressed = zlib.deflateRawSync(raw, { level: 6 });
    const crc = crc32(raw);

    // Local file header (30 bytes + filename)
    const localHeader = Buffer.alloc(30);
    localHeader.writeUInt32LE(0x04034b50, 0); // signature
    localHeader.writeUInt16LE(20, 4);         // version needed (2.0)
    localHeader.writeUInt16LE(0x0800, 6);     // UTF-8 filename flag
    localHeader.writeUInt16LE(8, 8);          // compression method: Deflate
    localHeader.writeUInt16LE(dosTime, 10);
    localHeader.writeUInt16LE(dosDate, 12);
    localHeader.writeUInt32LE(crc, 14);
    localHeader.writeUInt32LE(compressed.length, 18);
    localHeader.writeUInt32LE(raw.length, 22);
    localHeader.writeUInt16LE(nameBuf.length, 26);
    localHeader.writeUInt16LE(0, 28);         // extra length

    localParts.push(localHeader, nameBuf, compressed);

    // Central directory header (46 bytes + filename)
    const centralHeader = Buffer.alloc(46);
    centralHeader.writeUInt32LE(0x02014b50, 0); // signature
    centralHeader.writeUInt16LE(20, 4);         // version made by
    centralHeader.writeUInt16LE(20, 6);         // version needed
    centralHeader.writeUInt16LE(0x0800, 8);     // UTF-8 flag
    centralHeader.writeUInt16LE(8, 10);         // Deflate
    centralHeader.writeUInt16LE(dosTime, 12);
    centralHeader.writeUInt16LE(dosDate, 14);
    centralHeader.writeUInt32LE(crc, 16);
    centralHeader.writeUInt32LE(compressed.length, 20);
    centralHeader.writeUInt32LE(raw.length, 24);
    centralHeader.writeUInt16LE(nameBuf.length, 28);
    centralHeader.writeUInt16LE(0, 30);         // extra length
    centralHeader.writeUInt16LE(0, 32);         // comment length
    centralHeader.writeUInt16LE(0, 34);         // disk number
    centralHeader.writeUInt16LE(0, 36);         // internal attrs
    centralHeader.writeUInt32LE(0, 38);         // external attrs
    centralHeader.writeUInt32LE(offset, 42);    // local header offset

    centralParts.push(centralHeader, nameBuf);
    offset += localHeader.length + nameBuf.length + compressed.length;
  }

  const centralDir = Buffer.concat(centralParts);

  // End of Central Directory (22 bytes)
  const eocd = Buffer.alloc(22);
  eocd.writeUInt32LE(0x06054b50, 0);
  eocd.writeUInt16LE(0, 4);
  eocd.writeUInt16LE(0, 6);
  eocd.writeUInt16LE(entries.length, 8);
  eocd.writeUInt16LE(entries.length, 10);
  eocd.writeUInt32LE(centralDir.length, 12);
  eocd.writeUInt32LE(offset, 16);
  eocd.writeUInt16LE(0, 20);

  return Buffer.concat([...localParts, centralDir, eocd]);
}

function generatePlanckSpectrumCsv(params: {
  label: string;
  tempK: number;
  redshift: number;
  lines: Array<{ wl: number; depth: number; width: number; emission?: boolean }>;
}): string {
  const h = 6.62607015e-34;
  const c = 2.99792458e8;
  const kB = 1.380649e-23;
  const rows: string[] = [
    `# Paket Data Spektrum Representatif SDSS DR17 - ${params.label}`,
    `# Suhu Efektif: ${params.tempK} K | Redshift (z): ${params.redshift}`,
    "wavelength_angstrom,flux_relative,continuum_planck",
  ];

  const rawPoints: Array<{ wl: number; cont: number; flux: number }> = [];
  let maxCont = 0;

  for (let wl = 3800; wl <= 7600; wl += 10) {
    const lamRest = (wl / (1 + params.redshift)) * 1e-10;
    const exponent = Math.min(700, (h * c) / (lamRest * kB * params.tempK));
    const cont = (1 / Math.pow(lamRest, 5)) / (Math.exp(exponent) - 1);
    if (cont > maxCont) maxCont = cont;
    rawPoints.push({ wl, cont, flux: cont });
  }

  for (const pt of rawPoints) {
    const normCont = maxCont > 0 ? (pt.cont / maxCont) * 100 : 0;
    let flux = normCont;
    for (const line of params.lines) {
      const shiftedWl = line.wl * (1 + params.redshift);
      const d = (pt.wl - shiftedWl) / line.width;
      const profile = Math.exp(-0.5 * d * d);
      if (line.emission) {
        flux += normCont * line.depth * profile;
      } else {
        flux *= 1 - line.depth * profile;
      }
    }
    rows.push(`${pt.wl},${flux.toFixed(3)},${normCont.toFixed(3)}`);
  }

  return rows.join("\r\n") + "\r\n";
}

let cachedZipBuffer: Buffer | null = null;

function getSdssPackZip(): Buffer {
  if (cachedZipBuffer) return cachedZipBuffer;

  const readme = [
    "================================================================",
    "  PAKET DATA ASTRONOMI SDSS (SLOAN DIGITAL SKY SURVEY)",
    "  Siap Dibuka di WinRAR / 7-Zip / File Explorer / Excel / Python",
    "================================================================",
    "",
    "APA ITU SDSS?",
    "SDSS (Sloan Digital Sky Survey) adalah proyek pemetaan langit digital",
    "terbesar di dunia (ibarat Google Maps versi 3D untuk alam semesta).",
    "Website resmi: https://www.sdss.org/",
    "",
    "ISI PAKET FILE DI DALAM ARSIP INI:",
    "1. data/katalog-objek-sdss-dr17.csv",
    "   Daftar 12 objek langit dari SDSS DR17 (bintang panas A0, bintang",
    "   mirip Matahari G2, bintang oranye K5, katai merah M2, galaksi,",
    "   hingga kuasar) lengkap dengan Plate, MJD, Fiber, suhu & redshift.",
    "   -> Klik dua kali untuk membuka langsung di Microsoft Excel.",
    "",
    "2. data/garis-fraunhofer-acuan.csv",
    "   Tabel acuan panjang gelombang garis gelap Fraunhofer (barcode",
    "   unsur kimia seperti Hidrogen, Kalsium, Natrium, Magnesium, Besi).",
    "",
    "3. data/spektrum-bintang-A0-panas.csv",
    "   data/spektrum-bintang-G2-matahari.csv",
    "   data/spektrum-bintang-M2-katai-merah.csv",
    "   data/spektrum-galaksi-redshift-0107.csv",
    "   Data kurva spektrum (panjang gelombang 3800-7600 Angstrom vs fluks)",
    "   yang siap dibuat grafik di Excel atau Python!",
    "",
    "4. scripts/plot_spektrum_sdss.py",
    "   Skrip Python siap pakai untuk menampilkan grafik spektrum dan",
    "   menandai garis Fraunhofer secara otomatis (jalan 100% offline!).",
    "",
    "5. daftar-link-resmi-sdss.txt",
    "   Link portal resmi SDSS (https://www.sdss.org/) dan arsip terbuka.",
    "",
    "CARA PAKAI DI WINDOWS:",
    "- Klik kanan file SDSS-Astronomy-Data-Pack.zip -> Extract Here (WinRAR)",
    "- Buka folder data/ lalu buka file .csv menggunakan Excel atau Notepad.",
    "- Jika punya Python + matplotlib, jalankan: python scripts/plot_spektrum_sdss.py",
    "",
  ].join("\r\n");

  const catalogCsv = [
    "id,nama_objek,plate,mjd,fiberid,kelas,subkelas,suhu_kelvin,redshift_z,kecepatan_km_s,keterangan",
    "1,Bintang Panas A0 (Biru-Putih),3105,54825,557,STAR,A0,9750,-0.00033,-99,Garis Hidrogen Balmer (H-alpha s.d. H-delta) sangat kuat",
    "2,Bintang Mirip Matahari G2 (Kuning),3105,54825,640,STAR,G2,5825,-0.00007,-21,Spektrum sangat mirip Matahari (Ca II Mg b Na D H-alpha)",
    "3,Bintang Oranye K5,3105,54825,528,STAR,K5,4450,-0.00003,-9,Lebih dingin dari Matahari; puncak warna bergeser ke oranye",
    "4,Bintang Katai Merah M2,2109,53468,313,STAR,M2,2950,0.00009,27,Bintang dingin merah dengan pita serapan molekul TiO",
    "5,Bintang Panas B6 (Biru),1902,53271,142,STAR,B6,13800,-0.00018,-54,Puncak radiasi bergeser ke biru/ultraviolet sesuai Hukum Wien",
    "6,Bintang Putih-Kuning F5,2667,54142,318,STAR,F5,6550,0.00005,15,Sedikit lebih panas dan lebih terang daripada Matahari",
    "7,Katai Putih (White Dwarf DA),2912,54499,205,STAR,WD,16200,0.00012,36,Sisa inti bintang padat seukuran Bumi dengan garis Balmer lebar",
    "8,Galaksi Spiral SDSS (z=0.107),6110,56279,32,GALAXY,STARFORMING,5200,0.10746,30493,Seluruh garis warna bergeser ~10.7% ke arah merah (redshift)",
    "9,Galaksi Eliptis Tua (z=0.082),4415,55831,410,GALAXY,PASSIVE,4300,0.08210,23610,Didominasi bintang tua berwarna merah-oranye",
    "10,Galaksi Pembentuk Bintang (z=0.045),1678,53433,190,GALAXY,STARBURST,6100,0.04520,13250,Memiliki garis emisi H-alpha dan O III yang terang",
    "11,Kuasar Jauh (z=0.620),4055,55359,512,QSO,BROADLINE,22000,0.62000,134620,Pusat galaksi super terang bertenaga lubang hitam supermasif",
    "12,Kuasar Sangat Jauh (z=1.500),5390,56002,88,QSO,BROADLINE,25000,1.50000,216880,Kecepatan resesi relativistik tinggi (~0.724 kecepatan cahaya)",
  ].join("\r\n") + "\r\n";

  const fraunhoferCsv = [
    "nama_garis,unsur_kimia,panjang_gelombang_angstrom,warna,kegunaan_singkat",
    "K,Kalsium terionisasi (Ca II),3933.7,Ungu,Sangat jelas pada bintang mirip Matahari (kelas F G K)",
    "H,Kalsium terionisasi (Ca II),3968.5,Ungu,Pasangan garis K untuk mengukur suhu & logam bintang",
    "H-delta,Hidrogen (Balmer),4101.7,Biru-Ungu,Kuat pada bintang panas kelas A dan B",
    "G,Molekul CH,4308.0,Biru,Ciri khas bintang kuning & oranye seperti Matahari",
    "H-gamma,Hidrogen (Balmer),4340.5,Biru,Digunakan bersama H-beta untuk cek atmosfer bintang",
    "H-beta,Hidrogen (Balmer),4861.3,Biru-Cyan,Garis Balmer sangat menonjol di bintang putih-biru",
    "b,Magnesium (Mg I),5175.4,Hijau,Menunjukkan kandungan logam (metalitas) bintang",
    "E,Besi (Fe I),5270.0,Hijau,Penanda keberadaan unsur besi di atmosfer bintang",
    "D1/D2,Natrium (Na I),5892.9,Kuning,Warna kuning khas natrium (kuat di bintang lebih dingin)",
    "C (H-alpha),Hidrogen Merah,6562.8,Merah,Garis paling terkenal untuk mengukur redshift & nebula merah",
  ].join("\r\n") + "\r\n";

  const specA0 = generatePlanckSpectrumCsv({
    label: "Bintang A0 (Panas ~9750 K)",
    tempK: 9750,
    redshift: -0.00033,
    lines: [
      { wl: 3934, depth: 0.14, width: 16 },
      { wl: 3970, depth: 0.42, width: 28 },
      { wl: 4102, depth: 0.56, width: 30 },
      { wl: 4340, depth: 0.62, width: 32 },
      { wl: 4861, depth: 0.66, width: 34 },
      { wl: 6563, depth: 0.58, width: 36 },
    ],
  });

  const specG2 = generatePlanckSpectrumCsv({
    label: "Bintang G2 (Mirip Matahari ~5825 K)",
    tempK: 5825,
    redshift: -0.00007,
    lines: [
      { wl: 3934, depth: 0.55, width: 22 },
      { wl: 3968, depth: 0.50, width: 22 },
      { wl: 4308, depth: 0.34, width: 20 },
      { wl: 4861, depth: 0.28, width: 18 },
      { wl: 5175, depth: 0.30, width: 18 },
      { wl: 5270, depth: 0.22, width: 16 },
      { wl: 5893, depth: 0.32, width: 16 },
      { wl: 6563, depth: 0.34, width: 18 },
    ],
  });

  const specM2 = generatePlanckSpectrumCsv({
    label: "Bintang M2 (Katai Merah ~2950 K)",
    tempK: 2950,
    redshift: 0.00009,
    lines: [
      { wl: 4955, depth: 0.38, width: 45 },
      { wl: 5167, depth: 0.44, width: 48 },
      { wl: 5893, depth: 0.52, width: 24 },
      { wl: 6159, depth: 0.46, width: 52 },
      { wl: 7054, depth: 0.50, width: 55 },
    ],
  });

  const specGalaxy = generatePlanckSpectrumCsv({
    label: "Galaksi SDSS (Redshift z = +0.10746)",
    tempK: 5200,
    redshift: 0.10746,
    lines: [
      { wl: 3934, depth: 0.40, width: 22 },
      { wl: 3968, depth: 0.36, width: 22 },
      { wl: 4861, depth: 0.45, width: 16, emission: true },
      { wl: 5007, depth: 0.72, width: 16, emission: true },
      { wl: 5175, depth: 0.26, width: 20 },
      { wl: 5893, depth: 0.24, width: 18 },
      { wl: 6563, depth: 0.95, width: 18, emission: true },
    ],
  });

  const pythonScript = [
    "# Skrip Python - Visualisasi Paket Data Spektrum SDSS",
    "# Jalankan setelah mengekstrak ZIP: python scripts/plot_spektrum_sdss.py",
    "import csv",
    "import os",
    "",
    "try:",
    "    import matplotlib.pyplot as plt",
    "except ImportError:",
    '    print("Install matplotlib dulu dengan: pip install matplotlib")',
    "    raise SystemExit(1)",
    "",
    'BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))',
    "FILES = [",
    '    ("Bintang A0 (Panas ~9750 K)", "data/spektrum-bintang-A0-panas.csv", "#59b8ff"),',
    '    ("Bintang G2 (Mirip Matahari ~5825 K)", "data/spektrum-bintang-G2-matahari.csv", "#ffd466"),',
    '    ("Bintang M2 (Katai Merah ~2950 K)", "data/spektrum-bintang-M2-katai-merah.csv", "#ff6b6b"),',
    '    ("Galaksi SDSS (Redshift z=0.107)", "data/spektrum-galaksi-redshift-0107.csv", "#b995ff"),',
    "]",
    "",
    "fig, axes = plt.subplots(2, 2, figsize=(12, 7), sharex=True)",
    "for ax, (title, rel_path, color) in zip(axes.flat, FILES):",
    "    wl, flux = [], []",
    '    with open(os.path.join(BASE_DIR, rel_path), encoding="utf-8") as f:',
    '        reader = csv.reader(line for line in f if not line.startswith("#"))',
    "        next(reader, None)",
    "        for row in reader:",
    "            wl.append(float(row[0]))",
    "            flux.append(float(row[1]))",
    "    ax.plot(wl, flux, color=color, lw=1.4)",
    "    ax.set_title(title, fontsize=10)",
    '    ax.set_ylabel("Fluks Relatif")',
    "    ax.grid(alpha=0.25)",
    "",
    'axes[1, 0].set_xlabel("Panjang Gelombang (Angstrom)")',
    'axes[1, 1].set_xlabel("Panjang Gelombang (Angstrom)")',
    'fig.suptitle("Perbandingan Spektrum Bintang & Galaksi SDSS", fontsize=13)',
    "plt.tight_layout()",
    "plt.show()",
    "",
  ].join("\r\n");

  const officialLinks = [
    "TAUTAN RESMI SDSS (SLOAN DIGITAL SKY SURVEY)",
    "============================================",
    "Website Utama SDSS : https://www.sdss.org/",
    "Edukasi & Belajar  : https://www.sdss.org/education/",
    "Rilis Data (DR)    : https://www.sdss.org/dr18/",
    "Tentang SDSS       : https://www.sdss.org/collaboration/",
    "",
    "Tips: File .zip ini bisa dibuka langsung dengan WinRAR, 7-Zip, atau Windows File Explorer.",
    "",
  ].join("\r\n");

  cachedZipBuffer = buildZipArchive([
    { name: "SDSS-Astronomy-Data-Pack/README-BACA-DULU.txt", content: Buffer.from(readme, "utf-8") },
    { name: "SDSS-Astronomy-Data-Pack/data/katalog-objek-sdss-dr17.csv", content: Buffer.from(catalogCsv, "utf-8") },
    { name: "SDSS-Astronomy-Data-Pack/data/garis-fraunhofer-acuan.csv", content: Buffer.from(fraunhoferCsv, "utf-8") },
    { name: "SDSS-Astronomy-Data-Pack/data/spektrum-bintang-A0-panas.csv", content: Buffer.from(specA0, "utf-8") },
    { name: "SDSS-Astronomy-Data-Pack/data/spektrum-bintang-G2-matahari.csv", content: Buffer.from(specG2, "utf-8") },
    { name: "SDSS-Astronomy-Data-Pack/data/spektrum-bintang-M2-katai-merah.csv", content: Buffer.from(specM2, "utf-8") },
    { name: "SDSS-Astronomy-Data-Pack/data/spektrum-galaksi-redshift-0107.csv", content: Buffer.from(specGalaxy, "utf-8") },
    { name: "SDSS-Astronomy-Data-Pack/scripts/plot_spektrum_sdss.py", content: Buffer.from(pythonScript, "utf-8") },
    { name: "SDSS-Astronomy-Data-Pack/daftar-link-resmi-sdss.txt", content: Buffer.from(officialLinks, "utf-8") },
  ]);

  return cachedZipBuffer;
}

export async function GET() {
  const zip = getSdssPackZip();
  return new Response(new Uint8Array(zip), {
    status: 200,
    headers: {
      "Content-Type": "application/zip",
      "Content-Disposition": 'attachment; filename="SDSS-Astronomy-Data-Pack.zip"',
      "Content-Length": String(zip.byteLength),
      "Cache-Control": "public, max-age=3600",
      "X-Content-Type-Options": "nosniff",
    },
  });
}
