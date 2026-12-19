import { fetchSdssSpectrum } from "@/lib/sdss";

function parsePositiveInt(raw: string | null, min: number, max: number): number | null {
  if (!raw || !/^\d+$/.test(raw.trim())) return null;
  const val = Number(raw.trim());
  if (!Number.isInteger(val) || val < min || val > max) return null;
  return val;
}

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const plate = parsePositiveInt(searchParams.get("plate"), 1, 99999);
  const mjd = parsePositiveInt(searchParams.get("mjd"), 50000, 70000);
  const fiberid = parsePositiveInt(searchParams.get("fiberid"), 1, 2000);

  if (plate === null || mjd === null || fiberid === null) {
    return new Response(
      JSON.stringify({
        error:
          "Parameter tidak valid. Masukkan angka bulat untuk plate, mjd (50000–70000), dan fiberid (1–2000).",
      }),
      {
        status: 400,
        headers: {
          "Content-Type": "application/json; charset=utf-8",
          "Cache-Control": "no-store",
        },
      }
    );
  }

  try {
    const result = await fetchSdssSpectrum(plate, mjd, fiberid);
    return new Response(JSON.stringify(result), {
      status: 200,
      headers: {
        "Content-Type": "application/json; charset=utf-8",
        "Cache-Control": "public, s-maxage=86400, stale-while-revalidate=604800",
        "X-Content-Type-Options": "nosniff",
      },
    });
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    const status = message.includes("tidak ditemukan") ? 404 : 502;
    return new Response(JSON.stringify({ error: message }), {
      status,
      headers: {
        "Content-Type": "application/json; charset=utf-8",
        "Cache-Control": "no-store",
      },
    });
  }
}
