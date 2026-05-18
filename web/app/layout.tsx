import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Data Quality Monitor",
  description: "Multi-source feed monitoring for investment systems",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="shell">{children}</div>
      </body>
    </html>
  );
}
