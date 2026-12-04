export interface ShortlistItem {
  college_id: number;
  dte_code: string;
  college_name: string;
  city?: string | null;
  district?: string | null;
  branch_name?: string;
  choice_code?: string;
  bucket?: string;
  expected_cutoff_percentile?: number | null;
  fees_per_year?: number | null;
  median_package_lpa?: number | null;
  autonomous?: boolean;
}

const SHORTLIST_KEY = "maha_engg_shortlist_v1";
const COMPARE_KEY = "maha_engg_compare_v1";
const CHECKLIST_KEY = "maha_engg_docs_v1";

export function getShortlist(): ShortlistItem[] {
  if (typeof window === "undefined") return [];
  try {
    return JSON.parse(localStorage.getItem(SHORTLIST_KEY) || "[]");
  } catch {
    return [];
  }
}

export function toggleShortlist(item: ShortlistItem): ShortlistItem[] {
  const list = getShortlist();
  const key = `${item.dte_code}::${item.choice_code || "COLLEGE"}`;
  const idx = list.findIndex((x) => `${x.dte_code}::${x.choice_code || "COLLEGE"}` === key);
  const next = idx >= 0 ? list.filter((_, i) => i !== idx) : [item, ...list];
  localStorage.setItem(SHORTLIST_KEY, JSON.stringify(next));
  window.dispatchEvent(new Event("maha-storage-change"));
  return next;
}

export function removeShortlist(dteCode: string, choiceCode?: string): ShortlistItem[] {
  const list = getShortlist();
  const key = `${dteCode}::${choiceCode || "COLLEGE"}`;
  const next = list.filter((x) => `${x.dte_code}::${x.choice_code || "COLLEGE"}` !== key);
  localStorage.setItem(SHORTLIST_KEY, JSON.stringify(next));
  window.dispatchEvent(new Event("maha-storage-change"));
  return next;
}

export function getCompareIds(): string[] {
  if (typeof window === "undefined") return [];
  try {
    return JSON.parse(localStorage.getItem(COMPARE_KEY) || "[]");
  } catch {
    return [];
  }
}

export function toggleCompareId(dteCode: string): string[] {
  const ids = getCompareIds();
  let next: string[];
  if (ids.includes(dteCode)) {
    next = ids.filter((x) => x !== dteCode);
  } else {
    next = [...ids, dteCode].slice(-3);
  }
  localStorage.setItem(COMPARE_KEY, JSON.stringify(next));
  window.dispatchEvent(new Event("maha-storage-change"));
  return next;
}

export function getDocChecklistState(): Record<string, boolean> {
  if (typeof window === "undefined") return {};
  try {
    return JSON.parse(localStorage.getItem(CHECKLIST_KEY) || "{}");
  } catch {
    return {};
  }
}

export function setDocChecked(docId: string, val: boolean): Record<string, boolean> {
  const curr = getDocChecklistState();
  const next = { ...curr, [docId]: val };
  localStorage.setItem(CHECKLIST_KEY, JSON.stringify(next));
  return next;
}
