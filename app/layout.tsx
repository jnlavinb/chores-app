import type { Metadata } from "next";
import { Inter } from "next/font/google";
import Link from "next/link"; // Import the Link component
import "./globals.css";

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
    <html lang="en">
      <body className={inter.className}>
        {/* Simple Navigation Bar */}
        <nav className="p-4 bg-gray-800 text-white flex gap-4">
          <Link href="/" className="hover:text-yellow-400">Home</Link>
          <Link href="/login" className="hover:text-yellow-400">Login</Link>
          <Link href="/signup" className="hover:text-yellow-400">Sign Up</Link>
          <Link href="/chat" className="hover:text-yellow-400">Chat</Link>
        </nav>
        
        {/* Page content will be rendered here */}
        {children}
      </body>
    </html>
  );
}
