import type { Metadata } from "next";
import { Kalam, Mukta } from "next/font/google";
import "./globals.css";

const hand = Kalam({ weight: ["400", "700"], subsets: ["latin"], variable: "--hand" });
const text = Mukta({ weight: ["400", "500", "700"], subsets: ["latin"], variable: "--text" });

export const metadata: Metadata = {
  title: "Maths tutor that finds the missing idea",
  description: "Checks Class 10 maths line by line, finds the likely cause of a mistake, and changes how it helps.",
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en-IN" className={`${hand.variable} ${text.variable}`}>
      <body>{children}</body>
    </html>
  );
}
