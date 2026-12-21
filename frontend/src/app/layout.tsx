import type { Metadata } from "next";
import "katex/dist/katex.min.css";
import "./globals.css";
import { HomeCenterProvider } from "@/context/HomeCenterContext";

export const metadata: Metadata = {
  title: "Electrical Engineering Excel Workbench & Home Center (v3.0)",
  description:
    "Hệ thống 10 Workbooks Bảng tính Kỹ thuật Điện Excel-Sheet & Không gian Đa người dùng Home Center chuẩn IEC / IEEE / QCVN / DNV",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="vi">
      <body className="antialiased">
        <HomeCenterProvider>{children}</HomeCenterProvider>
      </body>
    </html>
  );
}
