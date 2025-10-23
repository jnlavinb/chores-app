// app/layout.tsx
import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import ErrorToast from "./components/ErrorToast";
import ConditionalHeader from "./components/ConditionalHeader";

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
      <body className={`${inter.className} flex flex-col h-screen`}>
        {/* Header condicional basado en ruta */}
        <ConditionalHeader />
        
        {/* Contenido principal */}
        <main className="flex-grow overflow-auto">
          {children}
        </main>
        
        {/* Toast de errores global */}
        <ErrorToast />
      </body>
    </html>
  );
}