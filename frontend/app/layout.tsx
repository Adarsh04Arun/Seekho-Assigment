import type { Metadata } from "next";
import { Hanken_Grotesk, STIX_Two_Text } from "next/font/google";
import { Nav } from "@/components/Nav";
import "./globals.css";

const maths = STIX_Two_Text({ weight: "400", subsets: ["latin", "greek"], variable: "--maths" });
const text = Hanken_Grotesk({ weight: ["400", "600"], subsets: ["latin"], variable: "--text" });

export const metadata: Metadata = {
  title: "Maths Tutor: find the step that went wrong",
  description: "Check your Class 10 maths line by line, and get a hint for the exact step that needs fixing.",
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en-IN" className={`${maths.variable} ${text.variable}`}>
      <body><Nav />{children}</body>
    </html>
  );
}
