// app/layout.tsx

import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import ErrorToast from "./components/ErrorToast";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Chores App",
  description: "Gestiona las tareas de tu hogar de forma inteligente.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full">
      {/* Se mantiene tu estructura de layout y se añade la clase de la fuente */}
      <body className={`${inter.className} flex flex-col h-screen`}>
        <main className="flex-grow">
          {children}
        </main>
        {/* Se mantiene tu componente ErrorToast */}
        <ErrorToast />
      </body>
    </html>
  );
}