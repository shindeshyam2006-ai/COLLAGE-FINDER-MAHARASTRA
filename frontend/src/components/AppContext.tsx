"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { dict, type Lang } from "@/lib/i18n";
import { getCompareIds, getShortlist } from "@/lib/storage";

interface AppCtxType {
  lang: Lang;
  setLang: (l: Lang) => void;
  t: (typeof dict)["en"] | (typeof dict)["mr"];
  shortlistCount: number;
  compareCount: number;
}

const AppContext = createContext<AppCtxType>({
  lang: "en",
  setLang: () => {},
  t: dict.en,
  shortlistCount: 0,
  compareCount: 0,
});

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");
  const [shortlistCount, setShortlistCount] = useState(0);
  const [compareCount, setCompareCount] = useState(0);

  useEffect(() => {
    const saved = localStorage.getItem("maha_lang_v1") as Lang | null;
    if (saved === "en" || saved === "mr") setLangState(saved);

    const sync = () => {
      setShortlistCount(getShortlist().length);
      setCompareCount(getCompareIds().length);
    };
    sync();
    window.addEventListener("maha-storage-change", sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener("maha-storage-change", sync);
      window.removeEventListener("storage", sync);
    };
  }, []);

  const setLang = (l: Lang) => {
    setLangState(l);
    localStorage.setItem("maha_lang_v1", l);
  };

  return (
    <AppContext.Provider value={{ lang, setLang, t: dict[lang], shortlistCount, compareCount }}>
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  return useContext(AppContext);
}
