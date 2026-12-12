export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const APP_URL = "https://web-astronomy-byaliffandra.vercel.app/?installed=1";

export async function GET() {
  const html = `<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Astronomy · Learn &amp; Play</title>
  <meta http-equiv="refresh" content="0; url=${APP_URL}">
  <style>
    :root { color-scheme: dark; font-family: "Segoe UI", sans-serif; background: #050916; color: #eef6ff; }
    body { margin: 0; min-height: 100vh; display: grid; place-items: center; text-align: center; padding: 24px; background: radial-gradient(circle at 50% 25%, #12336b, #050916 70%); }
    .box { max-width: 380px; padding: 28px 24px; border: 1px solid #3ca6ff; border-radius: 20px; background: rgba(10, 22, 46, 0.94); box-shadow: 0 18px 50px rgba(0, 0, 0, 0.55); }
    h1 { margin: 0 0 8px; font-size: 24px; }
    p { margin: 0 0 18px; color: #b7d1f2; font-size: 14px; line-height: 1.6; }
    a { display: inline-block; padding: 11px 20px; border-radius: 999px; background: linear-gradient(135deg, #1b78f2, #0c47cc); color: #fff; font-weight: 700; text-decoration: none; }
  </style>
  <script>window.location.replace(${JSON.stringify(APP_URL)});</script>
</head>
<body>
  <div class="box">
    <h1>Astronomy · Learn &amp; Play</h1>
    <p>Membuka aplikasi Astronomy…</p>
    <a href="${APP_URL}">Buka Astronomy Sekarang</a>
  </div>
</body>
</html>`;

  return new Response(html, {
    status: 200,
    headers: {
      "Content-Type": "text/html; charset=utf-8",
      "Content-Disposition": 'attachment; filename="Astronomy-App.html"',
      "Cache-Control": "no-store",
    },
  });
}
