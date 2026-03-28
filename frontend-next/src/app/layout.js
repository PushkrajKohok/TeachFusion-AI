import "./globals.css";

export const metadata = {
  title: "TeachFusion AI",
  description:
    "AI-powered multi-agent teaching assistant for professors — pedagogy meets intelligence.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
