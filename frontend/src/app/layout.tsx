import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "PageTurn — Library Management",
  description: "Neighborhood library management service",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body style={{ margin: 0, fontFamily: "system-ui, -apple-system, sans-serif", backgroundColor: "#f9fafb" }}>
        <nav style={{
          backgroundColor: "#1e293b",
          color: "#fff",
          padding: "12px 24px",
          display: "flex",
          gap: "24px",
          alignItems: "center",
        }}>
          <strong style={{ fontSize: "18px", marginRight: "16px" }}>PageTurn</strong>
          <a href="/" style={{ color: "#cbd5e1", textDecoration: "none" }}>Books</a>
          <a href="/members" style={{ color: "#cbd5e1", textDecoration: "none" }}>Members</a>
          <a href="/borrowings" style={{ color: "#cbd5e1", textDecoration: "none" }}>Borrowings</a>
        </nav>
        <main style={{ maxWidth: "960px", margin: "24px auto", padding: "0 16px" }}>
          {children}
        </main>
      </body>
    </html>
  );
}
