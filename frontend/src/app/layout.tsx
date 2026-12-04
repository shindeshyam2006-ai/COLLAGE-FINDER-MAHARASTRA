import type { Metadata } from "next";
import "./globals.css";
import { AppProvider } from "@/components/AppContext";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";

export const metadata: Metadata = {
  title: "Maharashtra Engineering College Predictor | Official CAP & JoSAA Cutoffs",
  description:
    "Predict engineering colleges in Maharashtra using 5 years of official State CET Cell CAP (2022–2026) and JoSAA cutoffs, MahaFRA fees, NIRF placements, and district-wise rankings.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-[#faf9f6] font-sans text-slate-900 antialiased flex flex-col">
        <AppProvider>
          <Navbar />
          <main className="flex-1">{children}</main>
          <Footer />
        </AppProvider>
      </body>
    </html>
  );
}
