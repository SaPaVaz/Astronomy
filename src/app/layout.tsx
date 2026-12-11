import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Astronomy · Learn & Play",
  description: "Astronomy — Learn & Play: Visualisasi Tata Surya, Pelajaran Astronomi, dan Cosmic Quest",
  manifest: "/manifest.json",
  icons: {
    icon: "/favicon.png?v=2",
    apple: "/icons/apple-touch-icon.png?v=2",
  },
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
