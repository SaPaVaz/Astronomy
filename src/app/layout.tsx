import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Astronomy · Solar System & Cosmic Quest",
  description: "Visualisasi Tata Surya, Pelajaran Astronomi, dan Game Cosmic Quest",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="id">
      <body
        style={{
          margin: 0,
          minHeight: "100vh",
          background: "#050916",
          color: "#eef4ff",
          fontFamily: '"Segoe UI", sans-serif',
        }}
      >
        {children}
      </body>
    </html>
  );
}
