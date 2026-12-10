import Link from "next/link";

export default function NotFound() {
  return (
    <main
      style={{
        minHeight: "100vh",
        display: "grid",
        placeItems: "center",
        padding: "24px",
        textAlign: "center",
        background:
          "radial-gradient(circle at 20% 20%, rgba(83,137,211,.22), transparent 24rem), linear-gradient(145deg, #080e20, #040713 65%, #080817)",
      }}
    >
      <div
        style={{
          maxWidth: "460px",
          padding: "32px",
          borderRadius: "20px",
          border: "1px solid #3c5477",
          background: "rgba(12, 21, 39, 0.88)",
          boxShadow: "0 20px 60px rgba(0, 0, 0, 0.55)",
        }}
      >
        <h1 style={{ margin: "0 0 10px", fontSize: "40px" }}>404</h1>
        <p style={{ margin: "0 0 22px", color: "#aabbd2", lineHeight: 1.6 }}>
          Halaman astronomi yang kamu cari tidak ditemukan.
        </p>
        <Link
          href="/"
          style={{
            display: "inline-block",
            padding: "10px 18px",
            borderRadius: "12px",
            border: "1px solid #5d7ba4",
            background: "#172742",
            color: "#eef4ff",
            textDecoration: "none",
            fontWeight: 600,
          }}
        >
          Kembali ke Beranda
        </Link>
      </div>
    </main>
  );
}
