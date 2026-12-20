import fsp from "node:fs/promises";
import path from "node:path";
import { getAuthenticatedUser } from "@/lib/auth";
import { jsonResponse } from "@/lib/storage";

async function requireAdmin(request: Request): Promise<Response | null> {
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
    return jsonResponse(403, { error: "Akses ditolak. Profil Pembuat khusus Admin." });
  }
  return null;
}

export async function GET_INFO(request: Request) {
  const denied = await requireAdmin(request);
  if (denied) return denied;

  return jsonResponse(
    200,
    {
      creator: {
        fullName: "Rafandra Adelard Alif",
        nicknames: "Fandra · Rafa · Alif",
        age: "13 Tahun",
        birthDate: "11 November 2013",
        origin: "Lahir di Tasik",
        residence: "Tinggal di Samarinda (Kalimantan Timur) · Belajar di Tasik",
        school: "Pelajar Jaz Academy",
        photoUrl: "/api/admin/creator/photo",
        intro:
          "Hello namaku Rafandra adelard alif kalian bisa memanggilku Fandra, Rafa, atau juga Alif, teman-temanku memanggilku Fandra aku pelajar dari Jaz academy.",
        jazTitle: "Apa itu Jaz Academy ??",
        jazBody:
          "Jaz academy adalah sekolah yang cenderung belajar tentang ilmu komputer / IT, di Jaz academy juga kita gak belajar bahasa inggris yang gampang, kita langsung belajar tentang IELTS, latihan practice speaking english, oh ya disini juga kita dilatih untuk mandiri.",
        bioTitle: "Rafandra Adelard Alif",
        bioBody:
          "Umurku 13 tahun aku lahir 11 November 2013, aku lahir di Tasik tapi sekarang aku lagi ikut tinggal di Kalimantan timur tepatnya di Samarinda, aku sedang belajar di Tasik, yaaaa... sebenarnya aku ditawarin sama temanku untuk belajar bareng di Jaz academy, menurut aku Jaz academy lumayan asik juga sih, aku bikin website ini cuma ngeprompt doang ke antigravity karena aku belum bisa untuk bikin website sendiri makanya aku cuma ngeprompt doang.",
      },
    },
    { "Cache-Control": "private, no-store" }
  );
}

export async function GET_PHOTO(request: Request) {
  const denied = await requireAdmin(request);
  if (denied) return denied;

  const photoPath = path.join(process.cwd(), "src", "assets", "creator-profile.jpg");
  try {
    const data = await fsp.readFile(photoPath);
    return new Response(new Uint8Array(data), {
      status: 200,
      headers: {
        "Content-Type": "image/jpeg",
        "Content-Length": String(data.byteLength),
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
      },
    });
  } catch {
    return jsonResponse(404, { error: "Foto profil pembuat tidak ditemukan." });
  }
}
