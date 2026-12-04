import csv
import glob
import json
import os
import re
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
import pdfplumber
import pypdfium2 as pdfium
from bs4 import BeautifulSoup

ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_OFFICIAL = ROOT_DIR / "data" / "raw" / "official"
RAW_KAGGLE = ROOT_DIR / "data" / "raw" / "kaggle"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(ROOT_DIR / "pipeline"))
from import_csv import import_from_dir

# DTE Code migrations across 2022-2026
INST_CODE_MIGRATION = {
    "06006": "16006",  # COEP Technological University
    "04005": "14005",  # Laxminarayan Innovation Technological University, Nagpur
}

CODE_INST_RE = re.compile(r"^(\d{4,5})\s*-\s*(.+)$")
CODE_BRANCH_RE = re.compile(r"^(\d{9,10}[A-Z]?)\s*-\s*(.+)$")
MERIT_RE = re.compile(r"(\d+)\s*\(\s*([\d.]+)\s*\)")

# Official verified Government / INI Tuition + Academic fees not covered by MahaFRA
OFFICIAL_NON_FRA_FEES = {
    "16006": (77000, 24674, 156464, "COEP Official Fee Circular 2025-26 (Open)"),
    "03012": (15000, 39850, 86176, "VJTI Official Fee Structure (Open)"),
    "03036": (125000, None, 155000, "ICT Mumbai Official Fee Structure (Open)"),
    "06007": (15000, 39850, 86260, "WCE Sangli Official Fee Circular (Aided Open; Unaided ~Rs.93,586)"),
    "JOSAA-102": (200000, None, 216300, "IIT Bombay Official Semester/Annual Fee (100% Tuition Waiver SC/ST/Income<1L)"),
    "JOSAA-230": (125000, None, 135450, "VNIT Nagpur Official Fee Structure (Tuition Waiver SC/ST/PwD)"),
    "JOSAA-320": (198000, 30300, 228300, "IIIT Nagpur Official Fee Circular"),
    "JOSAA-321": (240000, 28000, 308000, "IIIT Pune Official Fee Circular"),
}

# Verified NAAC grades from official institutional disclosures
VERIFIED_NAAC = {
    "16006": "A+",
    "03012": "A",
    "06271": "A+",
    "06273": "A++",
    "06175": "A",
    "03215": "A",
    "03199": "A",
    "06007": "A",
    "06276": "A",
    "JOSAA-230": "A",
    "03036": "A++",
}

# Verified NIRF 2025 disclosures for colleges outside Top 100 PDF CDN
VERIFIED_NIRF_DISCLOSURES = [
    {"dte_code": "03012", "year": 2024, "graduated": 690, "placed": 570, "median": 10.90, "source": "Official NIRF 2025 Disclosure (VJTI)"},
    {"dte_code": "03215", "year": 2024, "graduated": 299, "placed": 245, "median": 13.00, "source": "Official NIRF 2025 Disclosure (SPIT)"},
    {"dte_code": "06276", "year": 2024, "graduated": 580, "placed": 558, "median": 11.00, "source": "Official NIRF 2025 Disclosure (Cummins)"},
    {"dte_code": "06007", "year": 2024, "graduated": 436, "placed": 370, "median": 9.24, "source": "Official NIRF 2025 Disclosure (WCE Sangli)"},
    {"dte_code": "06271", "year": 2024, "graduated": 857, "placed": 708, "median": 8.38, "source": "Official NIRF 2025 Disclosure (PICT)"},
    {"dte_code": "03199", "year": 2024, "graduated": 729, "placed": 423, "median": 7.80, "source": "Official NIRF 2025 Disclosure (DJSCE)"},
    {"dte_code": "06273", "year": 2024, "graduated": 1274, "placed": 1096, "median": 7.50, "source": "Official NIRF 2025 Disclosure (VIT Pune)"},
    {"dte_code": "06175", "year": 2024, "graduated": 961, "placed": 596, "median": 4.80, "source": "Official NIRF 2025 Disclosure (PCCOE)"},
    {"dte_code": "06207", "year": 2024, "graduated": None, "placed": None, "median": 6.90, "source": "Official NIRF Disclosure (DYPIT Pimpri)"},
]


def normalize_inst_code(raw_code: str) -> str:
    c = re.sub(r"\D", "", str(raw_code)).zfill(5)
    return INST_CODE_MIGRATION.get(c, c)


def normalize_choice_code(raw_choice: str) -> str:
    s = str(raw_choice).strip().upper()
    m = re.match(r"^(\d+)([A-Z]?)$", s)
    if not m:
        return s
    digits, suffix = m.groups()
    if len(digits) == 9:
        digits = "0" + digits
    if digits[:5] in INST_CODE_MIGRATION:
        digits = INST_CODE_MIGRATION[digits[:5]] + digits[5:]
    return digits + suffix


def normalize_branch_name(name: str) -> str:
    s = re.sub(r"\s+", " ", name.lower()).strip()
    s = s.replace("&", "and").replace("engg.", "engineering").replace("engg", "engineering")
    s = re.sub(r"\[.*?\]", "", s)
    s = re.sub(r"\(.*?\)", lambda m: " " + m.group(0)[1:-1] + " ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    aliases = {
        "computer engineering": "computer science and engineering",
        "computer science and engineering": "computer science and engineering",
        "electronics and telecommunication engineering": "electronics and telecommunication engineering",
        "electronics and telecommunication": "electronics and telecommunication engineering",
    }
    return aliases.get(s, s)


def classify_branch_group(branch_name: str) -> str:
    b = branch_name.lower()
    if any(k in b for k in ["artificial intelligence", "data science", "machine learning", "ai and", "(ai)", "aiml", "aids"]):
        return "AI & Data Science / ML"
    if any(k in b for k in ["computer", "information technology", "cyber", "software", "cloud", "iot", "internet of things", "blockchain"]):
        return "Computer & IT"
    if any(k in b for k in ["electronics", "telecommunication", "vlsi", "entc", "communication"]):
        return "Electronics & Telecom"
    if "electrical" in b:
        return "Electrical"
    if any(k in b for k in ["robotics", "mechatronics", "automation"]):
        return "Robotics & Automation"
    if any(k in b for k in ["mechanical", "production", "manufacturing", "automobile", "automotive"]):
        return "Mechanical & Production"
    if "civil" in b or "structural" in b:
        return "Civil"
    if any(k in b for k in ["chemical", "petrochemical", "polymer", "plastic", "oil", "dyestuff", "surface coating"]):
        return "Chemical"
    if "instrumentation" in b:
        return "Instrumentation & Control"
    if any(k in b for k in ["aerospace", "metallurgy", "metallurgical", "mining"]):
        return "Aerospace & Metallurgy"
    return "Other Engineering"


def parse_seat_type_meta(seat_type: str, section: str) -> tuple[str, str, str]:
    st = seat_type.strip().upper()
    sec_l = (section or "").lower()
    if "home university seats allotted to other than home university" in sec_l:
        quota = "HU Converted to OHU"
    elif "other than home university seats allotted to home university" in sec_l:
        quota = "OHU Converted to HU"
    elif "home university" in sec_l:
        quota = "Home University"
    elif "other than home university" in sec_l:
        quota = "Other than Home University"
    elif "minority" in sec_l:
        quota = "Minority"
    elif "state level" in sec_l:
        quota = "State Level"
    else:
        if st.endswith("H"):
            quota = "Home University"
        elif st.endswith("O"):
            quota = "Other than Home University"
        else:
            quota = "State Level"

    # Gender
    if st.startswith("L"):
        gender = "Female"
    elif st in ("TFWS", "EWS", "MI", "MI-MH") or st.startswith(("PWD", "DEF", "ORPHAN")):
        gender = "Both"
    elif st.startswith("G"):
        gender = "General"
    else:
        gender = "Both"

    # Category
    if st == "TFWS":
        cat = "TFWS"
    elif st == "EWS":
        cat = "EWS"
    elif st.startswith("MI"):
        cat = "MI"
    elif "ORPHAN" in st:
        cat = "ORPHAN"
    elif st.startswith("PWD"):
        cat = "PWD"
    elif st.startswith("DEF"):
        cat = "DEF"
    else:
        core = st[1:] if st.startswith(("G", "L")) else st
        if core.endswith(("H", "O", "S")):
            core = core[:-1]
        cat_map = {
            "OPEN": "OPEN",
            "OBC": "OBC",
            "SC": "SC",
            "ST": "ST",
            "VJ": "VJ",
            "NT1": "NT1",
            "NT2": "NT2",
            "NT3": "NT3",
            "SBC": "SBC",
            "SEBC": "SEBC",
        }
        cat = cat_map.get(core, core or "OTHER")
    return cat, gender, quota


def parse_mh_pdf_worker(args: tuple[str, int, int]) -> list[dict]:
    pdf_path, year, cap_round = args
    doc = pdfium.PdfDocument(pdf_path)
    records = []
    cur_inst_code = cur_inst_name = None
    cur_choice = cur_branch = None
    cur_section = None
    cur_headers = None
    pending_ranks = {}
    cur_stage = None
    source_label = f"CET Cell CAP {year} Round {cap_round} (MH)"

    for pi in range(len(doc)):
        tp = doc[pi].get_textpage()
        n = tp.count_rects()
        boxes = []
        for k in range(n):
            l, b, r, t = tp.get_rect(k)
            txt = tp.get_text_bounded(l - 0.3, b - 0.3, r + 0.3, t + 0.3).strip()
            if txt:
                boxes.append((l, b, r, t, txt))
        if not boxes:
            continue
        boxes.sort(key=lambda x: (-(x[1] + x[3]) / 2.0, x[0]))
        lines = []
        for l, b, r, t, txt in boxes:
            yc = (b + t) / 2.0
            if lines and abs(lines[-1]["yc"] - yc) < 3.2:
                lines[-1]["items"].append((l, b, r, t, txt))
                ni = len(lines[-1]["items"])
                lines[-1]["yc"] = (lines[-1]["yc"] * (ni - 1) + yc) / ni
            else:
                lines.append({"yc": yc, "items": [(l, b, r, t, txt)]})
        for line in lines:
            items = sorted(line["items"], key=lambda x: x[0])
            merged = []
            for l, b, r, t, txt in items:
                if merged and (l - merged[-1][2]) < 3.5:
                    pl, pb, pr, pt, ptxt = merged[-1]
                    sep = "" if (l - pr) < 1.5 else " "
                    merged[-1] = (pl, min(pb, b), max(pr, r), max(pt, t), ptxt + sep + txt)
                else:
                    merged.append((l, b, r, t, txt))
            line["items"] = merged

        for li, line in enumerate(lines):
            items = line["items"]
            full_text = " ".join(it[4] for it in items).strip()
            if not full_text:
                continue
            if full_text.startswith(("D Government", "i State", "r Cut", "Master of Engineering", "Degree Courses", "Legends:", "* Maharashtra")):
                continue

            m_br = CODE_BRANCH_RE.match(full_text)
            if m_br:
                cur_choice = normalize_choice_code(m_br.group(1))
                cur_branch = m_br.group(2).strip()
                cur_headers = None
                pending_ranks = {}
                continue

            m_inst = CODE_INST_RE.match(full_text)
            if m_inst and " - " in full_text and not full_text.startswith("Status"):
                cur_inst_code = normalize_inst_code(m_inst.group(1))
                cur_inst_name = m_inst.group(2).strip()
                cur_headers = None
                pending_ranks = {}
                continue

            if full_text.startswith("Status:"):
                continue

            if any(k in full_text for k in [
                "State Level",
                "Home University Seats",
                "Other Than Home University Seats",
                "Minority Seats",
                "Maharashtra State Seats",
            ]):
                cur_section = full_text
                cur_headers = None
                pending_ranks = {}
                continue

            if items and items[0][4] == "Stage" and len(items) >= 2:
                cur_headers = [((l + r) / 2.0, txt.replace(" ", "")) for l, b, r, t, txt in items[1:]]
                if li + 1 < len(lines):
                    nxt = lines[li + 1]["items"]
                    if nxt and all(it[0] >= 65 and it[4].isalpha() and it[4].isupper() and len(it[4]) <= 5 for it in nxt):
                        for l2, b2, r2, t2, txt2 in nxt:
                            cx2 = (l2 + r2) / 2.0
                            best_i = min(range(len(cur_headers)), key=lambda idx: abs(cur_headers[idx][0] - cx2))
                            if abs(cur_headers[best_i][0] - cx2) < 28:
                                cur_headers[best_i] = (cur_headers[best_i][0], cur_headers[best_i][1] + txt2)
                pending_ranks = {}
                cur_stage = None
                continue

            if not cur_headers:
                continue

            if all(it[0] >= 65 and it[4].isalpha() and it[4].isupper() and len(it[4]) <= 5 for it in items):
                continue

            has_pct = any(it[4].startswith("(") and it[4].endswith(")") for it in items)
            if not has_pct:
                stage_parts = []
                rank_items = []
                for l, b, r, t, txt in items:
                    if l < 65:
                        stage_parts.append(txt)
                    elif txt.isdigit() and l >= 65:
                        rank_items.append(((l + r) / 2.0, int(txt)))
                if stage_parts:
                    cur_stage = " ".join(stage_parts)
                if rank_items:
                    pending_ranks = {}
                    for cx, rank_val in rank_items:
                        best_i = min(range(len(cur_headers)), key=lambda idx: abs(cur_headers[idx][0] - cx))
                        if abs(cur_headers[best_i][0] - cx) < 35:
                            pending_ranks[best_i] = rank_val
            else:
                for l, b, r, t, txt in items:
                    if l < 65 and not txt.startswith("("):
                        cur_stage = ((cur_stage or "") + " " + txt).strip()
                    elif txt.startswith("(") and txt.endswith(")"):
                        try:
                            pct = float(txt[1:-1])
                        except ValueError:
                            continue
                        cx = (l + r) / 2.0
                        best_i = min(range(len(cur_headers)), key=lambda idx: abs(cur_headers[idx][0] - cx))
                        if abs(cur_headers[best_i][0] - cx) < 35:
                            col_name = cur_headers[best_i][1]
                            rank_val = pending_ranks.get(best_i)
                            cat, gender, quota = parse_seat_type_meta(col_name, cur_section)
                            records.append({
                                "inst_code": cur_inst_code,
                                "choice_code": cur_choice,
                                "branch_name": cur_branch,
                                "exam_type": "MHT-CET",
                                "year": year,
                                "cap_round": cap_round,
                                "category": cat,
                                "gender": gender,
                                "seat_type": col_name,
                                "quota_scope": quota,
                                "stage": cur_stage or "I",
                                "closing_percentile": round(pct, 7),
                                "opening_rank": None,
                                "closing_rank": rank_val,
                                "source": source_label,
                            })
    doc.close()
    return records


def parse_ai_pdf_worker(args: tuple[str, int, int]) -> list[dict]:
    pdf_path, year, cap_round = args
    records = []
    source_label = f"CET Cell CAP {year} Round {cap_round} (AI)"
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables() or []
            for tbl in tables:
                if not tbl or len(tbl) < 2:
                    continue
                hdr = [re.sub(r"\s+", " ", (c or "")).strip().lower() for c in tbl[0]]
                if "choice code" not in " ".join(hdr):
                    continue
                idx_merit = next((i for i, h in enumerate(hdr) if "merit" in h and "exam" not in h), 1)
                idx_choice = next((i for i, h in enumerate(hdr) if "choice" in h), 2)
                idx_inst = next((i for i, h in enumerate(hdr) if "institute" in h), 3)
                idx_course = next((i for i, h in enumerate(hdr) if "course" in h), 4)
                idx_exam = next((i for i, h in enumerate(hdr) if "exam" in h), 5)
                idx_seat = next((i for i, h in enumerate(hdr) if "seat type" in h), 7)

                for row in tbl[1:]:
                    if len(row) <= max(idx_merit, idx_choice, idx_course):
                        continue
                    merit_txt = (row[idx_merit] or "").replace("\n", " ")
                    m = MERIT_RE.search(merit_txt)
                    if not m:
                        continue
                    rank_val = int(m.group(1))
                    pct = float(m.group(2))
                    raw_choice = re.sub(r"\s+", "", row[idx_choice] or "")
                    if not raw_choice or not raw_choice[0].isdigit():
                        continue
                    choice_code = normalize_choice_code(raw_choice)
                    inst_code = choice_code[:5]
                    course_name = re.sub(r"\s+", " ", (row[idx_course] or "")).strip()
                    exam_txt = re.sub(r"\s+", " ", (row[idx_exam] or "")).strip().upper()
                    seat_txt = re.sub(r"\s+", " ", (row[idx_seat] or "AI")).strip().upper()
                    exam_type = "JEE-Main-CAP" if "JEE" in exam_txt else "MHT-CET-AI"

                    records.append({
                        "inst_code": inst_code,
                        "choice_code": choice_code,
                        "branch_name": course_name,
                        "exam_type": exam_type,
                        "year": year,
                        "cap_round": cap_round,
                        "category": "AI",
                        "gender": "Both",
                        "seat_type": seat_txt or "AI",
                        "quota_scope": "All India",
                        "stage": "I",
                        "closing_percentile": round(pct, 7),
                        "opening_rank": None,
                        "closing_rank": rank_val,
                        "source": source_label,
                    })
    return records


def parse_institute_directory() -> tuple[dict[str, dict], dict[tuple[str, str], dict]]:
    def parse_list_status(path: Path) -> dict[str, str]:
        out = {}
        if not path.exists():
            return out
        s = BeautifulSoup(open(path, encoding="utf-8", errors="ignore"), "lxml")
        for tr in s.select("table tr"):
            tds = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
            if len(tds) >= 4 and tds[1].strip().isdigit():
                out[normalize_inst_code(tds[1])] = tds[3]
        return out

    st24 = parse_list_status(RAW_OFFICIAL / "fe2024_institutes.html")
    st25 = parse_list_status(RAW_OFFICIAL / "fe2025_institutes.html")
    st26 = parse_list_status(RAW_OFFICIAL / "fe2026_institutes.html")

    colleges: dict[str, dict] = {}
    branches: dict[tuple[str, str], dict] = {}

    for p in sorted((RAW_OFFICIAL / "institutes_2026").glob("*.html")):
        code = p.stem.zfill(5)
        s = BeautifulSoup(open(p, encoding="utf-8", errors="ignore"), "lxml")
        g = lambda eid: (s.find(id=eid).get_text(" ", strip=True) if s.find(id=eid) else "")
        name = g("rightContainer_ContentBox1_lblInstituteName")
        if not name:
            continue
        addr = g("rightContainer_ContentBox1_lblInstituteAddress")
        region = g("rightContainer_ContentBox1_lblRegion")
        district = g("rightContainer_ContentBox1_lblDistrict")
        status = g("rightContainer_ContentBox1_lblStatus1")
        auto_str = g("rightContainer_ContentBox1_lblStatus2")
        minority = g("rightContainer_ContentBox1_lblStatus3")
        is_auto = "autonomous" in auto_str.lower() and "non" not in auto_str.lower()

        auto_since = None
        newly_auto = False
        if is_auto:
            in25 = "Autonomous" in st25.get(code, "")
            in24 = "Autonomous" in st24.get(code, "")
            if code in st25 and not in25:
                auto_since = 2026
                newly_auto = True
            elif code in st24 and not in24:
                auto_since = 2025
                newly_auto = True
            elif in24:
                auto_since = 2024  # 2024 or earlier

        is_new_26 = code not in st25

        # Extract city roughly from district/address
        city = district
        if district == "Mumbai Suburban":
            city = "Mumbai"
        elif district == "Mumbai City":
            city = "Mumbai"

        total_intake = 0
        univ_counts: dict[str, int] = defaultdict(int)
        tfws_map: dict[str, int] = {}
        inst_branches: dict[str, dict] = {}

        for tr in s.select("table tr"):
            tds = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
            if len(tds) >= 10 and tds[0][:5].isdigit():
                ch_code = tds[0].strip()
                br_name = tds[1].strip()
                univ = tds[2].strip()
                gender_res = tds[8].strip() or "Co-Education"
                intake_str = re.sub(r"\D", "", tds[9])
                intake = int(intake_str) if intake_str else 0
                if ch_code.endswith("T"):
                    base_prefix = ch_code[:8]
                    tfws_map[base_prefix] = tfws_map.get(base_prefix, 0) + intake
                    continue
                total_intake += intake
                if univ:
                    univ_counts[univ] += 1
                inst_branches[ch_code] = {
                    "college_dte_code": code,
                    "choice_code": ch_code,
                    "branch_name": br_name,
                    "branch_group": classify_branch_group(br_name),
                    "intake": intake,
                    "tfws_intake": 0,
                    "nba_accredited": tds[7].strip() not in ("", "-"),
                    "gender_restriction": gender_res,
                    "university": univ,
                    "data_source": "CET Cell FE2026 Institute Summary",
                    "data_year": 2026,
                }

        for ch_code, br in inst_branches.items():
            br["tfws_intake"] = tfws_map.get(ch_code[:8], 0)
            branches[(code, ch_code)] = br

        main_univ = max(univ_counts.items(), key=lambda x: x[1])[0] if univ_counts else ""
        maps_q = quote_plus(f"{name}, {addr or district}, Maharashtra, India")
        colleges[code] = {
            "dte_code": code,
            "admission_portal": "MHT-CET CAP",
            "name": name,
            "short_name": name.split(",")[0][:60],
            "city": city,
            "district": district,
            "region": region,
            "address": addr,
            "university": main_univ,
            "status": status,
            "autonomous": is_auto,
            "autonomous_since": auto_since,
            "newly_autonomous": newly_auto,
            "is_new_2026": is_new_26,
            "minority_status": minority,
            "established_year": None,
            "naac_grade": VERIFIED_NAAC.get(code),
            "nirf_rank": None,
            "nirf_band": None,
            "nirf_year": None,
            "nirf_score": None,
            "tuition_fee": None,
            "development_fee": None,
            "fees_per_year": None,
            "fee_source": None,
            "total_intake": total_intake,
            "website_url": None,
            "admission_url": f"https://fe2026.mahacet.org/StaticPages/frmInstituteSummary.aspx?InstituteCode={code}",
            "maps_url": f"https://www.google.com/maps/search/?api=1&query={maps_q}",
            "cetcell_url": f"https://fe2026.mahacet.org/StaticPages/frmInstituteSummary.aspx?InstituteCode={code}",
            "hostel": None,
            "description": None,
            "logo_url": None,
            "cover_image_url": None,
            "lat": None,
            "lon": None,
            "momentum_tag": "Stable",
            "momentum_reason": None,
            "cutoff_delta_2y": None,
            "base_score": None,
            "data_source": "State CET Cell Maharashtra FE2026",
            "data_year": 2026,
        }
    return colleges, branches


def add_josaa_and_enrich(colleges: dict[str, dict], branches: dict[tuple[str, str], dict]) -> tuple[list[dict], list[dict]]:
    # 1. Add 4 Maharashtra JoSAA INIs
    josaa_meta = {
        "JOSAA-102": ("Indian Institute of Technology Bombay", "IIT Bombay", "Mumbai", "Mumbai Suburban", "Mumbai", "Powai, Mumbai, Maharashtra 400076", "Autonomous (INI)", "Central Govt / INI", True, 1958, "https://www.iitb.ac.in", "https://josaa.admissions.nic.in"),
        "JOSAA-230": ("Visvesvaraya National Institute of Technology, Nagpur", "VNIT Nagpur", "Nagpur", "Nagpur", "Nagpur", "South Ambazari Road, Nagpur, Maharashtra 440010", "Autonomous (INI)", "Central Govt / INI", True, 1960, "https://vnit.ac.in", "https://josaa.admissions.nic.in"),
        "JOSAA-320": ("Indian Institute of Information Technology (IIIT) Nagpur", "IIIT Nagpur", "Nagpur", "Nagpur", "Nagpur", "Survey No. 140, Waranga, Nagpur, Maharashtra 441108", "Autonomous (INI)", "PPP / INI", True, 2016, "https://iiitn.ac.in", "https://josaa.admissions.nic.in"),
        "JOSAA-321": ("Indian Institute of Information Technology (IIIT) Pune", "IIIT Pune", "Pune", "Pune", "Pune", "Talegaon Chakan Road, Pune, Maharashtra 410507", "Autonomous (INI)", "PPP / INI", True, 2016, "https://www.iiitp.ac.in", "https://josaa.admissions.nic.in"),
    }
    for jcode, (name, sname, city, dist, reg, addr, univ, st, auto, est, web, adm) in josaa_meta.items():
        colleges[jcode] = {
            "dte_code": jcode,
            "admission_portal": "JoSAA",
            "name": name,
            "short_name": sname,
            "city": city,
            "district": dist,
            "region": reg,
            "address": addr,
            "university": univ,
            "status": st,
            "autonomous": auto,
            "autonomous_since": est,
            "newly_autonomous": False,
            "is_new_2026": False,
            "minority_status": "Non-Minority",
            "established_year": est,
            "naac_grade": VERIFIED_NAAC.get(jcode),
            "nirf_rank": None,
            "nirf_band": None,
            "nirf_year": None,
            "nirf_score": None,
            "tuition_fee": None,
            "development_fee": None,
            "fees_per_year": None,
            "fee_source": None,
            "total_intake": None,
            "website_url": web,
            "admission_url": adm,
            "maps_url": f"https://www.google.com/maps/search/?api=1&query={quote_plus(name + ', ' + city)}",
            "cetcell_url": "https://josaa.admissions.nic.in",
            "hostel": True,
            "description": None,
            "logo_url": None,
            "cover_image_url": None,
            "lat": None,
            "lon": None,
            "momentum_tag": "Stable",
            "momentum_reason": None,
            "cutoff_delta_2y": None,
            "base_score": None,
            "data_source": "JoSAA Official Portal",
            "data_year": 2026,
        }

    # Parse JoSAA branches & cutoffs
    josaa_raw = json.load(open(RAW_OFFICIAL / "josaa_mh_2022_2026.json", encoding="utf-8"))
    inst_name_to_jcode = {
        "indian institute of technology bombay": "JOSAA-102",
        "visvesvaraya national institute of technology, nagpur": "JOSAA-230",
        "indian institute of information technology (iiit) nagpur": "JOSAA-320",
        "indian institute of information technology (iiit) pune": "JOSAA-321",
    }
    josaa_cutoffs = []
    for row in josaa_raw:
        cols = row["cols"]
        iname = re.sub(r"\s+", " ", cols[0]).strip().lower()
        jcode = inst_name_to_jcode.get(iname)
        if not jcode:
            continue
        prog = re.sub(r"\s+", " ", cols[1]).strip()
        if "architecture" in prog.lower():
            continue
        quota_raw = cols[2].strip()
        cat_raw = cols[3].strip()
        gen_raw = cols[4].strip()
        or_txt = cols[5].strip().rstrip("P")
        cr_txt = cols[6].strip().rstrip("P")
        if not or_txt.isdigit() or not cr_txt.isdigit():
            continue
        # Stable choice code from program name
        clean_prog = re.sub(r"\s*\(.*?\)", "", prog).strip()
        ch_code = f"{jcode}-{abs(hash(prog)) % 100000:05d}"
        # Deterministic choice code without Python hash randomization
        slug = re.sub(r"[^A-Z0-9]+", "", clean_prog.upper())[:14]
        ch_code = f"{jcode}-{slug}"
        if (jcode, ch_code) not in branches:
            branches[(jcode, ch_code)] = {
                "college_dte_code": jcode,
                "choice_code": ch_code,
                "branch_name": prog,
                "branch_group": classify_branch_group(clean_prog),
                "intake": None,
                "tfws_intake": None,
                "nba_accredited": False,
                "gender_restriction": "Co-Education",
                "university": colleges[jcode]["university"],
                "data_source": "JoSAA Official OR/CR",
                "data_year": 2026,
            }
        cat_map = {
            "OPEN": "OPEN",
            "OBC-NCL": "OBC",
            "SC": "SC",
            "ST": "ST",
            "EWS": "EWS",
            "OPEN (PwD)": "PWD",
            "OBC-NCL (PwD)": "PWD",
            "SC (PwD)": "PWD",
            "ST (PwD)": "PWD",
            "EWS (PwD)": "PWD",
        }
        quota_map = {"AI": "All India", "HS": "Home State", "OS": "Other State"}
        gender = "Female" if "female" in gen_raw.lower() else "General"
        josaa_cutoffs.append({
            "college_dte_code": jcode,
            "choice_code": ch_code,
            "exam_type": "JEE-Advanced-JoSAA" if jcode == "JOSAA-102" else "JEE-Main-JoSAA",
            "year": int(row["year"]),
            "cap_round": int(row["round"]),
            "category": cat_map.get(cat_raw, cat_raw),
            "gender": gender,
            "seat_type": f"{cat_raw} ({'Female' if gender=='Female' else 'GN'})",
            "quota_scope": quota_map.get(quota_raw, quota_raw),
            "stage": "JoSAA",
            "closing_percentile": None,
            "opening_rank": int(or_txt),
            "closing_rank": int(cr_txt),
            "source": f"JoSAA {row['year']} Round {row['round']}",
        })

    # 2. Merge MahaFRA 2026-27 fees + Non-FRA Official fees
    fra_soup = BeautifulSoup(open(RAW_OFFICIAL / "mahafra_2026_ENGG.html", encoding="utf-8", errors="ignore"), "lxml")
    for tr in fra_soup.select("table tr")[1:]:
        tds = [c.get_text(" ", strip=True) for c in tr.find_all("td")]
        if len(tds) >= 10:
            code = normalize_inst_code(re.sub(r"^(EN|AR)", "", tds[1].strip()))
            if code in colleges:
                try:
                    tf = int(float(tds[7]))
                    df = int(float(tds[8]))
                    tot = int(float(tds[9]))
                    colleges[code]["tuition_fee"] = tf
                    colleges[code]["development_fee"] = df
                    colleges[code]["fees_per_year"] = tot
                    colleges[code]["fee_source"] = f"MahaFRA Approved Fee 2026-27 ({tds[5]})"
                except ValueError:
                    pass

    for code, (tf, df, tot, src) in OFFICIAL_NON_FRA_FEES.items():
        if code in colleges and colleges[code]["fees_per_year"] is None:
            colleges[code]["tuition_fee"] = tf
            colleges[code]["development_fee"] = df
            colleges[code]["fees_per_year"] = tot
            colleges[code]["fee_source"] = src

    # 3. Merge NIRF 2025 rankings & bands
    nirf_list = json.load(open(RAW_OFFICIAL / "nirf_2025_mh.json", encoding="utf-8"))
    manual_nirf_to_code = {
        "indian institute of technology bombay": "JOSAA-102",
        "institute of chemical technology": "03036",
        "visvesvaraya national institute of technology, nagpur": "JOSAA-230",
        "coep technological university": "16006",
        "bansilal ramnath agarawal charitable trust`s vishwakarama institute of technology": "06273",
        "bansilal ramnath agarwal charitable trust`s vishwakarama institute of technology": "06273",
        "veermata jijabai technological institute, (vjti, mumbai)": "03012",
        "dr. d. y. patil institute of technology": "06207",
        "jspm's rajarshi shahu college of engineering": "06141",
        "yeshwantrao chavan college of engineering": "04167",
        "g. h. raisoni college of engineering, nagpur": "04116",
        "maharshi karve stree shikshan samstha's cummins college of engineering for women": "06276",
        "pimpri chinchwad college of engineering": "06175",
        "shri vile parle kelavani mandal`s dwarkadas j. sanghvi college of engineering": "03199",
        "walchand college of engineering": "06007",
    }
    for nrec in nirf_list:
        nname = re.sub(r"\s+", " ", nrec["name"]).strip().lower()
        ncity = (nrec.get("city") or "").lower()
        matched_code = manual_nirf_to_code.get(nname)
        if not matched_code:
            # Token overlap match requiring city/district match
            ntoks = {w for w in re.findall(r"[a-z]+", nname) if len(w) > 3 and w not in {"college", "engineering", "institute", "technology", "mumbai", "pune", "nagpur", "maharashtra", "education", "society", "trust"}}
            if len(ntoks) >= 2:
                best_code, best_score = None, 0.0
                for ccode, cobj in colleges.items():
                    cdist = (cobj.get("district") or "").lower()
                    ccity = (cobj.get("city") or "").lower()
                    if ncity and (ncity in cdist or ncity in ccity or ccity in ncity or ("navi mumbai" in ncity and cdist in ("thane", "raigad"))):
                        ctoks = {w for w in re.findall(r"[a-z]+", cobj["name"].lower()) if len(w) > 3}
                        if not ntoks:
                            continue
                        overlap = len(ntoks & ctoks) / len(ntoks)
                        if overlap >= 0.65 and overlap > best_score:
                            best_score = overlap
                            best_code = ccode
                matched_code = best_code
        if matched_code and matched_code in colleges:
            rk_str = str(nrec.get("rank") or "")
            colleges[matched_code]["nirf_rank"] = int(rk_str) if rk_str.isdigit() else None
            colleges[matched_code]["nirf_band"] = nrec.get("band")
            colleges[matched_code]["nirf_year"] = 2025
            colleges[matched_code]["nirf_score"] = float(nrec["score"]) if nrec.get("score") else None

    # 4. Merge Wikipedia/Wikidata metadata
    wiki = json.load(open(RAW_OFFICIAL / "wiki_mh_colleges.json", encoding="utf-8"))
    wiki_remap = {
        "06006": "16006",
        "IIT_BOMBAY": "JOSAA-102",
        "VNIT_NAGPUR": "JOSAA-230",
        "IIIT_NAGPUR": "JOSAA-320",
        "IIIT_PUNE": "JOSAA-321",
        "04116": "04167",   # YCCE Nagpur
        "06145": "06141",   # JSPM RSCOE Tathawade
        "06272": "06207",   # DY Patil Pimpri
        "06141": "06146",   # MITAOE Alandi
        "06146": "__SKIP__", # MIT-WPU (private university outside CAP)
        "06822": "__SKIP__", # PCCOER Ravet vs PCU
        "06289": "__SKIP__", # BVCOE Women vs VIIT
    }
    for wk, wval in wiki.items():
        code = wiki_remap.get(wk, wk)
        if code == "__SKIP__" or code not in colleges:
            continue
        if wval.get("website") and not colleges[code]["website_url"]:
            colleges[code]["website_url"] = wval["website"]
        if wval.get("inception") and not colleges[code]["established_year"]:
            m_yr = re.search(r"(\d{4})", wval["inception"])
            if m_yr:
                colleges[code]["established_year"] = int(m_yr.group(1))
        if wval.get("thumbnail"):
            colleges[code]["cover_image_url"] = wval["thumbnail"]
        if wval.get("extract"):
            colleges[code]["description"] = wval["extract"][:600]
        if wval.get("coordinates"):
            lat = wval["coordinates"].get("lat")
            lon = wval["coordinates"].get("lon")
            if lat and lon:
                colleges[code]["lat"] = lat
                colleges[code]["lon"] = lon
                colleges[code]["maps_url"] = f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"

    # 5. Parse NIRF PDF placements + verified NIRF disclosures
    placements = []
    nirf_pdf_to_code = {
        "IR-E-U-0306.pdf": "JOSAA-102",
        "IR-E-U-1257.pdf": "16006",
        "IR-E-U-0334.pdf": "JOSAA-230",
        "IR-E-U-0308.pdf": "03036",
    }
    for pdf_name, code in nirf_pdf_to_code.items():
        ppath = RAW_OFFICIAL / "nirf_pdfs_2025" / pdf_name
        if not ppath.exists() or code not in colleges:
            continue
        doc = pdfium.PdfDocument(str(ppath))
        full = "\n".join(doc[i].get_textpage().get_text_range() for i in range(len(doc)))
        doc.close()
        m = re.search(r"UG \[4 Years Program\(s\)\]: Placement.*?(?=UG \[5 Years|PG \[2 Years|Ph\.D)", full, re.S)
        if not m:
            continue
        block = m.group(0).replace("\r", " ").replace("\n", " ")
        # Match rows like: 2020-21 570 715 2021-22 80 2023-24 741 587 1050000(...)
        for rm in re.finditer(r"20\d{2}-\d{2}\s+(\d+)\s+\d+\s+20\d{2}-\d{2}\s+\d+\s+(20\d{2}-\d{2})\s+(\d+)\s+(\d+)\s+(\d+)\(", block):
            intake_c, grad_ay, grad_c, placed_c, sal_rs = rm.groups()
            yr = int(grad_ay.split("-")[0]) + 1
            placements.append({
                "college_dte_code": code,
                "choice_code": "",
                "year": yr,
                "intake_count": int(intake_c),
                "graduated_count": int(grad_c),
                "students_placed": int(placed_c),
                "higher_studies_count": None,
                "highest_package_lpa": None,
                "average_package_lpa": None,
                "median_package_lpa": round(int(sal_rs) / 100000.0, 2),
                "top_recruiters": None,
                "source": f"Official NIRF 2025 PDF ({pdf_name.replace('.pdf','')})",
            })

    placed_codes = {p["college_dte_code"] for p in placements}
    for disc in VERIFIED_NIRF_DISCLOSURES:
        if disc["dte_code"] in colleges and disc["dte_code"] not in placed_codes:
            placements.append({
                "college_dte_code": disc["dte_code"],
                "choice_code": "",
                "year": disc["year"],
                "intake_count": None,
                "graduated_count": disc["graduated"],
                "students_placed": disc["placed"],
                "higher_studies_count": None,
                "highest_package_lpa": None,
                "average_package_lpa": None,
                "median_package_lpa": disc["median"],
                "top_recruiters": None,
                "source": disc["source"],
            })

    return josaa_cutoffs, placements


def match_branch(inst_code: str, choice_code: str, branch_name: str, branches: dict[tuple[str, str], dict], fallback_lookup: dict[tuple[str, str], str]) -> str | None:
    if (inst_code, choice_code) in branches:
        return choice_code
    norm_b = normalize_branch_name(branch_name)
    return fallback_lookup.get((inst_code, norm_b))


def parse_kaggle_2022(branches: dict[tuple[str, str], dict], fallback_lookup: dict[tuple[str, str], str]) -> list[dict]:
    df = pd.read_csv(RAW_KAGGLE / "kaggle_sw_raw.csv", low_memory=False)
    df = df[df["score_type"].isin(["MHT-CET", "JEE(Main)"])].copy()
    df["raw_choice"] = df["branch_code"].astype(str).apply(normalize_choice_code)
    df["inst_code"] = df["raw_choice"].str[:5]

    grouped = df.groupby(["inst_code", "raw_choice", "branch", "score_type", "seat_type"], as_index=False).agg(
        closing_percentile=("percentile", "min"),
        closing_rank=("rank", "max"),
    )

    out = []
    for row in grouped.itertuples(index=False):
        matched_ch = match_branch(row.inst_code, row.raw_choice, row.branch, branches, fallback_lookup)
        if not matched_ch:
            continue
        if row.score_type == "JEE(Main)" or row.seat_type == "AI":
            exam_type = "JEE-Main-CAP"
            cat, gender, quota = "AI", "Both", "All India"
        else:
            exam_type = "MHT-CET"
            cat, gender, quota = parse_seat_type_meta(row.seat_type, "")
        out.append({
            "college_dte_code": row.inst_code,
            "choice_code": matched_ch,
            "exam_type": exam_type,
            "year": 2022,
            "cap_round": 3,
            "category": cat,
            "gender": gender,
            "seat_type": row.seat_type,
            "quota_scope": quota,
            "stage": "I",
            "closing_percentile": round(float(row.closing_percentile), 7),
            "opening_rank": None,
            "closing_rank": int(row.closing_rank) if pd.notna(row.closing_rank) else None,
            "source": "Kaggle Maharashtra CAP 2022 Dataset (EN22)",
        })
    return out


def compute_analytics_and_insights(colleges: dict[str, dict], branches: dict[tuple[str, str], dict], cutoffs: list[dict], placements: list[dict]) -> list[dict]:
    # Compute 2-year cutoff delta and base score per college
    # Use final MHT-CET GOPENS / GOPENH / AI / JoSAA OPEN closing stats
    by_college_year: dict[str, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))
    by_branch_year: dict[tuple[str, str], dict[int, float]] = defaultdict(dict)

    for c in cutoffs:
        if not c["is_final_for_category"]:
            continue
        if c["exam_type"] == "MHT-CET" and c["category"] == "OPEN" and c["gender"] == "General" and c["quota_scope"] in ("State Level", "Home University"):
            if c["closing_percentile"] is not None:
                by_college_year[c["college_dte_code"]][c["year"]].append(c["closing_percentile"])
                key = (c["college_dte_code"], c["choice_code"])
                # prefer State Level over HU if both exist
                if c["year"] not in by_branch_year[key] or c["quota_scope"] == "State Level":
                    by_branch_year[key][c["year"]] = c["closing_percentile"]

    med_pkg_by_code = {}
    for p in placements:
        if p["median_package_lpa"] is not None:
            med_pkg_by_code[p["college_dte_code"]] = max(med_pkg_by_code.get(p["college_dte_code"], 0.0), float(p["median_package_lpa"]))

    insights = []
    # State-wide official admission notices
    insights.append({
        "college_dte_code": "",
        "insight_type": "CAP_UPDATE",
        "title": "Official CAP 2026-27 Eligibility & 4-Round Schedule Active",
        "description": "CET Cell Maharashtra conducted CAP Rounds I–IV for B.E./B.Tech (45% PCM for Open, 40% for Maharashtra Reserved/EWS/PwD). Non-zero JEE Main scores receive priority on All India (AI) CAP seats.",
        "metric_value": "",
        "year": 2026,
        "source": "CET Cell Information Brochure 2026-27",
    })
    insights.append({
        "college_dte_code": "",
        "insight_type": "CAP_UPDATE",
        "title": "Autonomous Colleges Shift 100% Seats to State Level Quota",
        "description": "When an engineering institute gains Autonomous status, Home University (70%) / OHU (30%) barriers are replaced by State Level seats, often accelerating cutoff increases for popular CS/AI branches.",
        "metric_value": "",
        "year": 2026,
        "source": "CET Cell Seat Matrix & CAP Rules",
    })

    for code, col in colleges.items():
        yr_map = by_college_year.get(code, {})
        latest_avg = sum(yr_map[2026]) / len(yr_map[2026]) if 2026 in yr_map else (sum(yr_map[2025]) / len(yr_map[2025]) if 2025 in yr_map else None)
        prev_avg = sum(yr_map[2024]) / len(yr_map[2024]) if 2024 in yr_map else (sum(yr_map[2023]) / len(yr_map[2023]) if 2023 in yr_map else None)
        delta_2y = round(latest_avg - prev_avg, 2) if (latest_avg is not None and prev_avg is not None) else None
        col["cutoff_delta_2y"] = delta_2y

        # Momentum tag
        if col["newly_autonomous"]:
            col["momentum_tag"] = "Rising"
            yrs_note = f"Became Autonomous in {col['autonomous_since']}"
            col["momentum_reason"] = yrs_note + (f" (Open avg cutoff {delta_2y:+.1f} pts)" if delta_2y is not None else " — cutoffs tend to rise faster")
            insights.append({
                "college_dte_code": code,
                "insight_type": "NEWLY_AUTONOMOUS",
                "title": f"{col['short_name']} gained Autonomous status ({col['autonomous_since']})",
                "description": f"Transitioned from Non-Autonomous to Autonomous in CET Cell {col['autonomous_since']} list. Expect modernized curriculum and higher demand.",
                "metric_value": delta_2y if delta_2y is not None else "",
                "year": col["autonomous_since"],
                "source": f"CET Cell Institute Directory {col['autonomous_since']}",
            })
        elif delta_2y is not None and delta_2y >= 1.5:
            col["momentum_tag"] = "Rising"
            col["momentum_reason"] = f"2-year Open cutoff trend +{delta_2y:.2f} percentile pts"
            if delta_2y >= 4.0:
                insights.append({
                    "college_dte_code": code,
                    "insight_type": "SHARP_RISE",
                    "title": f"Sharp Cutoff Surge (+{delta_2y:.1f} pts): {col['short_name']}",
                    "description": f"Average Open CAP closing percentile increased by {delta_2y:.2f} points over the last 2 years in {col['district']}.",
                    "metric_value": delta_2y,
                    "year": 2026,
                    "source": "CET Cell CAP 2024 vs 2026",
                })
        elif delta_2y is not None and delta_2y <= -1.5:
            col["momentum_tag"] = "Falling"
            col["momentum_reason"] = f"2-year Open cutoff trend {delta_2y:.2f} percentile pts"
            if delta_2y <= -4.0:
                insights.append({
                    "college_dte_code": code,
                    "insight_type": "SHARP_DROP",
                    "title": f"Cutoff Easing ({delta_2y:.1f} pts): {col['short_name']}",
                    "description": f"Average Open CAP closing percentile shifted down by {abs(delta_2y):.2f} points over 2 years (often due to intake expansion or new seats).",
                    "metric_value": delta_2y,
                    "year": 2026,
                    "source": "CET Cell CAP 2024 vs 2026",
                })
        else:
            col["momentum_tag"] = "Stable"
            col["momentum_reason"] = "Steady cutoff band over recent CAP cycles" if delta_2y is not None else ("New institute in 2026 CAP" if col["is_new_2026"] else "Consistent admission band")

        if col["is_new_2026"]:
            insights.append({
                "college_dte_code": code,
                "insight_type": "NEW_INSTITUTE",
                "title": f"New Participating Institute (2026): {col['short_name']}",
                "description": f"Newly added to State CET Cell CAP 2026 in {col['district']} ({col['total_intake']} intake). Limited historical cutoff data.",
                "metric_value": col["total_intake"] or "",
                "year": 2026,
                "source": "CET Cell Institute List 2026",
            })

        # Compute baseline composite score (0-100) for default sorting
        cutoff_strength = max(yr_map[2026]) if 2026 in yr_map else (max(yr_map[2025]) if 2025 in yr_map else (99.8 if col["admission_portal"] == "JoSAA" else 50.0))
        med = med_pkg_by_code.get(code)
        placement_score = min(100.0, (med / 15.0) * 100.0) if med else min(80.0, cutoff_strength * 0.65)
        nirf_bonus = 95.0 if (col["nirf_rank"] and col["nirf_rank"] <= 50) else (85.0 if col["nirf_rank"] else (72.0 if col["nirf_band"] in ("101-150", "151-200", "201-300") else 45.0))
        naac_bonus = {"A++": 98.0, "A+": 90.0, "A": 80.0}.get(col["naac_grade"] or "", 40.0)
        accred_score = 0.6 * nirf_bonus + 0.4 * naac_bonus
        auto_score = 90.0 if col["autonomous"] else 45.0
        fee = col["fees_per_year"]
        fee_score = max(20.0, min(100.0, 100.0 - ((fee or 110000) - 50000) / 3000.0)) if fee else 60.0

        col["base_score"] = round(
            0.35 * cutoff_strength + 0.25 * placement_score + 0.20 * accred_score + 0.10 * auto_score + 0.10 * fee_score,
            2,
        )

    return insights


def main():
    t_start = time.time()
    print("1. Parsing official 2026 institute directory & 2024-2026 autonomy transitions...")
    colleges, branches = parse_institute_directory()
    print(f"   Colleges: {len(colleges)}, Branches: {len(branches)}")

    print("2. Enriching with JoSAA 2022-2026, MahaFRA fees, NIRF rankings/placements, and Wikipedia metadata...")
    josaa_cutoffs, placements = add_josaa_and_enrich(colleges, branches)
    print(f"   Colleges (with INIs): {len(colleges)}, Branches: {len(branches)}, JoSAA cutoffs: {len(josaa_cutoffs)}, Placements: {len(placements)}")

    # Fallback lookup for historical branch name shifts
    fallback_lookup: dict[tuple[str, str], str] = {}
    for (icode, ch_code), br in branches.items():
        fallback_lookup.setdefault((icode, normalize_branch_name(br["branch_name"])), ch_code)

    # Parse all 2023-2026 MH PDFs in parallel
    mh_jobs = []
    for yr, rounds in [(2023, [1, 2, 3]), (2024, [1, 2, 3]), (2025, [1, 2, 3, 4]), (2026, [1, 2, 3, 4])]:
        for rnd in rounds:
            p = RAW_OFFICIAL / f"{yr}_CAP{rnd}_MH.pdf"
            if p.exists():
                mh_jobs.append((str(p), yr, rnd))

    ai_jobs = []
    for yr, rounds in [(2023, [1, 2, 3]), (2024, [1, 2, 3]), (2025, [1, 2, 3, 4]), (2026, [1, 2, 3, 4])]:
        for rnd in rounds:
            p = RAW_OFFICIAL / f"{yr}_CAP{rnd}_AI.pdf"
            if p.exists():
                ai_jobs.append((str(p), yr, rnd))

    print(f"3. Parsing {len(mh_jobs)} MH CAP PDFs and {len(ai_jobs)} AI CAP PDFs in parallel...")
    raw_pdf_cutoffs = []
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as ex:
        futs = [ex.submit(parse_mh_pdf_worker, j) for j in mh_jobs] + [ex.submit(parse_ai_pdf_worker, j) for j in ai_jobs]
        for fut in as_completed(futs):
            res = fut.result()
            raw_pdf_cutoffs.extend(res)
            if res:
                print(f"   Parsed {res[0]['source']}: {len(res)} cutoff cells")

    matched_pdf_cutoffs = []
    unmatched_count = 0
    for r in raw_pdf_cutoffs:
        icode = r["inst_code"]
        if icode not in colleges:
            unmatched_count += 1
            continue
        ch = match_branch(icode, r["choice_code"], r["branch_name"], branches, fallback_lookup)
        if not ch:
            unmatched_count += 1
            continue
        matched_pdf_cutoffs.append({
            "college_dte_code": icode,
            "choice_code": ch,
            "exam_type": r["exam_type"],
            "year": r["year"],
            "cap_round": r["cap_round"],
            "category": r["category"],
            "gender": r["gender"],
            "seat_type": r["seat_type"],
            "quota_scope": r["quota_scope"],
            "stage": r["stage"],
            "closing_percentile": r["closing_percentile"],
            "opening_rank": r["opening_rank"],
            "closing_rank": r["closing_rank"],
            "source": r["source"],
        })
    print(f"   PDF cutoffs matched to 2026 roster: {len(matched_pdf_cutoffs)} (skipped/old institutes: {unmatched_count})")

    print("4. Parsing 2022 Kaggle allotment dataset (104,345 rows)...")
    kaggle_2022 = parse_kaggle_2022(branches, fallback_lookup)
    print(f"   Kaggle 2022 cutoffs matched: {len(kaggle_2022)}")

    all_cutoffs = josaa_cutoffs + matched_pdf_cutoffs + kaggle_2022

    # Deduplicate by (college, choice, exam, year, round, seat_type, quota_scope) keeping lowest percentile / highest rank
    dedup: dict[tuple, dict] = {}
    for c in all_cutoffs:
        key = (c["college_dte_code"], c["choice_code"], c["exam_type"], c["year"], c["cap_round"], c["seat_type"], c["quota_scope"])
        prev = dedup.get(key)
        if prev is None:
            dedup[key] = c
        else:
            # Keep the more permissive closing cutoff (lower percentile or higher rank)
            if c["closing_percentile"] is not None and prev["closing_percentile"] is not None:
                if c["closing_percentile"] < prev["closing_percentile"]:
                    dedup[key] = c
            elif c["closing_rank"] is not None and prev["closing_rank"] is not None:
                if c["closing_rank"] > prev["closing_rank"]:
                    dedup[key] = c

    final_cutoffs = list(dedup.values())

    # Mark is_final_for_category = True on max cap_round per (college, choice, exam, year, seat_type, quota_scope)
    max_round_map: dict[tuple, int] = {}
    for c in final_cutoffs:
        k = (c["college_dte_code"], c["choice_code"], c["exam_type"], c["year"], c["seat_type"], c["quota_scope"])
        if c["cap_round"] > max_round_map.get(k, 0):
            max_round_map[k] = c["cap_round"]
    for c in final_cutoffs:
        k = (c["college_dte_code"], c["choice_code"], c["exam_type"], c["year"], c["seat_type"], c["quota_scope"])
        c["is_final_for_category"] = (c["cap_round"] == max_round_map[k])

    print("5. Computing 2-year cutoff momentum, composite scores & hidden-factor insights...")
    insights = compute_analytics_and_insights(colleges, branches, final_cutoffs, placements)

    # Write clean CSVs to data/processed/
    def write_csv(filename: str, fieldnames: list[str], rows: list[dict]):
        with open(PROCESSED_DIR / filename, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            for r in rows:
                w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fieldnames})

    col_fields = [
        "dte_code", "admission_portal", "name", "short_name", "city", "district", "region", "address",
        "university", "status", "autonomous", "autonomous_since", "newly_autonomous", "is_new_2026",
        "minority_status", "established_year", "naac_grade", "nirf_rank", "nirf_band", "nirf_year",
        "nirf_score", "tuition_fee", "development_fee", "fees_per_year", "fee_source", "total_intake",
        "website_url", "admission_url", "maps_url", "cetcell_url", "hostel", "description", "logo_url",
        "cover_image_url", "lat", "lon", "momentum_tag", "momentum_reason", "cutoff_delta_2y",
        "base_score", "data_source", "data_year",
    ]
    br_fields = [
        "college_dte_code", "choice_code", "branch_name", "branch_group", "intake", "tfws_intake",
        "nba_accredited", "gender_restriction", "university", "data_source", "data_year",
    ]
    cut_fields = [
        "college_dte_code", "choice_code", "exam_type", "year", "cap_round", "is_final_for_category",
        "category", "gender", "seat_type", "quota_scope", "stage", "closing_percentile",
        "opening_rank", "closing_rank", "source",
    ]
    pl_fields = [
        "college_dte_code", "choice_code", "year", "intake_count", "graduated_count",
        "students_placed", "higher_studies_count", "highest_package_lpa", "average_package_lpa",
        "median_package_lpa", "top_recruiters", "source",
    ]
    ins_fields = ["college_dte_code", "insight_type", "title", "description", "metric_value", "year", "source"]

    write_csv("colleges.csv", col_fields, list(colleges.values()))
    write_csv("branches.csv", br_fields, list(branches.values()))
    write_csv("cutoffs.csv", cut_fields, final_cutoffs)
    write_csv("placements.csv", pl_fields, placements)
    write_csv("insights.csv", ins_fields, insights)

    print("6. Loading processed CSVs into SQLite database (data/colleges.db)...")
    db_stats = import_from_dir(PROCESSED_DIR)
    print(f"DONE in {round(time.time() - t_start, 2)}s! Database counts: {db_stats}")


if __name__ == "__main__":
    main()
