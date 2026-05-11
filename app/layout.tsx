import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Felix FinBoard｜个人金融行情观察面板",
  description: "A quiet financial dashboard for personal tracking.",
  icons: {
    icon: [{ url: "/favicon.svg", type: "image/svg+xml" }],
    shortcut: "/favicon.svg",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN" suppressHydrationWarning>
      <body>{children}</body>
    </html>
  );
}
