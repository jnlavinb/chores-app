// app/layout.tsx

import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import ErrorToast from "./components/ErrorToast";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Chore App",
  description: "Manage your household chores",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full">
      {/* The body is now a flex container that takes up the full screen height */}
      <body className={`${inter.className} flex flex-col h-screen`}>
        {/* The main content area will now grow to fill all available space */}
        <main className="flex-grow">
          {children}
        </main>
        <ErrorToast />
      </body>
    </html>
  );
}