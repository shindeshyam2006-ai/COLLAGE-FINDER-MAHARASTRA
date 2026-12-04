import os
import time
from typing import Optional
from fastapi import APIRouter
from pydantic import BaseModel, Field
import requests

router = APIRouter(prefix="/api", tags=["extras"])

# Simple TTL caches so external APIs aren't spammed
_NEWS_CACHE: dict = {"ts": 0.0, "items": []}
_WEATHER_CACHE: dict[str, tuple[float, dict]] = {}


class AdvisorRequest(BaseModel):
    pcm_percent: float
    mht_cet_percentile: Optional[float] = None
    jee_main_percentile: Optional[float] = None
    category: str = "OPEN"
    gender: str = "Male"
    home_university: str = "Home University"
    districts: list[str] = Field(default_factory=list)
    language: str = "en"  # en or mr
    top_safe: list[str] = Field(default_factory=list)
    top_target: list[str] = Field(default_factory=list)
    top_dream: list[str] = Field(default_factory=list)
    question: Optional[str] = None


@router.post("/advisor")
def ai_admission_advisor(req: AdvisorRequest):
    """
    Provides personalized CAP choice-filling & hidden-factor guidance grounded ONLY
    in the student's actual predicted Safe/Target/Dream list. Falls back cleanly to a
    deterministic rule-based summary if Gemini is unavailable.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    lang_note = "Marathi (Devanagari script, clear student-friendly Marathi)" if req.language == "mr" else "clear, practical English"

    fallback_summary = (
        f"For your profile ({req.category}, {req.gender}, {req.home_university}, "
        f"MHT-CET {req.mht_cet_percentile or 'N/A'}%ile, 12th PCM {req.pcm_percent:.1f}%): "
        f"put Dream choices at the top of your CAP Option Form (preferences 1-5), "
        f"followed by Target colleges ({', '.join(req.top_target[:3]) or 'your matched target options'}) in slots 6-15, "
        f"and anchor your list with Safe options ({', '.join(req.top_safe[:3]) or 'your safe backups'}). "
        f"Verify whether any target college recently gained Autonomous status (100% State Level quota, often tighter cutoffs) "
        f"and keep Caste Validity + Non-Creamy Layer ready before CAP verification."
    )

    if not api_key:
        return {"source": "Rule-based CAP Advisor", "advice": fallback_summary}

    prompt = (
        f"You are an expert Maharashtra Engineering CAP & JoSAA admission counselor. Respond in {lang_note} "
        f"in 4-5 concise bullet points (max 140 words total). NEVER invent cutoff numbers or colleges outside the list below.\n"
        f"Student Profile: 12th PCM={req.pcm_percent}%, MHT-CET={req.mht_cet_percentile}, JEE Main={req.jee_main_percentile}, "
        f"Category={req.category}, Gender={req.gender}, Quota={req.home_university}, Preferred Districts={req.districts or ['All Maharashtra']}.\n"
        f"Matched Dream options: {req.top_dream[:5]}\n"
        f"Matched Target options: {req.top_target[:5]}\n"
        f"Matched Safe options: {req.top_safe[:5]}\n"
        f"Student question: {req.question or 'How should I order my CAP Round option form and watch out for hidden factors?'}"
    )

    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        text = (resp.text or "").strip()
        if text:
            return {"source": "Gemini Admission Advisor", "advice": text}
    except Exception:
        pass

    return {"source": "Rule-based CAP Advisor", "advice": fallback_summary}


@router.get("/news")
def get_admission_news():
    """Returns live MHT-CET / JEE / Engineering admission updates via NewsAPI with 6-hour cache and safe fallback."""
    now = time.time()
    if _NEWS_CACHE["items"] and (now - _NEWS_CACHE["ts"]) < 21600:
        return {"source": "NewsAPI (cached)", "articles": _NEWS_CACHE["items"]}

    fallback = [
        {
            "title": "Official State CET Cell Engineering CAP Portal (A.Y. 2026-27)",
            "description": "Check official CAP Rounds I-IV allotment lists, vacancy matrices, and cutoffs directly on fe2026.mahacet.org.",
            "url": "https://fe2026.mahacet.org/StaticPages/HomePage",
            "published_at": "2026-08-01",
            "source_name": "State CET Cell Maharashtra",
        },
        {
            "title": "Maharashtra Fees Regulating Authority (MahaFRA) Approved Engineering Fees",
            "description": "Verify approved annual tuition and development fees for unaided engineering colleges across Maharashtra.",
            "url": "https://ay26-27.mahafraportal.org/ssi_prp_25/outer.php?q=fee_search_report",
            "published_at": "2026-07-15",
            "source_name": "MahaFRA Portal",
        },
        {
            "title": "JoSAA Official Opening & Closing Ranks Archive",
            "description": "Official round-wise ranks for IIT Bombay, VNIT Nagpur, IIIT Pune, and IIIT Nagpur.",
            "url": "https://josaa.admissions.nic.in",
            "published_at": "2026-07-20",
            "source_name": "JoSAA NIC",
        },
    ]

    api_key = os.getenv("NEWS_API_KEY", "").strip()
    if not api_key:
        return {"source": "Official Static Notices", "articles": fallback}

    try:
        r = requests.get(
            "https://newsapi.org/v2/everything",
            params={
                "q": '("MHT CET" OR "MHT-CET" OR "JoSAA" OR "JEE Advanced" OR "Maharashtra engineering admission")',
                "language": "en",
                "sortBy": "publishedAt",
                "pageSize": 6,
                "apiKey": api_key,
            },
            timeout=8,
        )
        if r.status_code == 200:
            data = r.json()
            arts = [
                {
                    "title": a.get("title"),
                    "description": a.get("description") or "",
                    "url": a.get("url"),
                    "published_at": (a.get("publishedAt") or "")[:10],
                    "source_name": (a.get("source") or {}).get("name") or "News",
                }
                for a in data.get("articles", [])
                if a.get("title") and "[Removed]" not in a.get("title", "")
            ]
            if arts:
                _NEWS_CACHE["ts"] = now
                _NEWS_CACHE["items"] = arts
                return {"source": "NewsAPI Live", "articles": arts}
    except Exception:
        pass

    return {"source": "Official Static Notices", "articles": fallback}


@router.get("/weather/{city}")
def get_city_weather(city: str):
    """Returns current campus weather for Maharashtra cities using OpenWeather (cached 1h)."""
    clean_city = city.strip().split(",")[0]
    key = clean_city.lower()
    now = time.time()
    if key in _WEATHER_CACHE and (now - _WEATHER_CACHE[key][0]) < 3600:
        return _WEATHER_CACHE[key][1]

    api_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
    if not api_key:
        return {"available": False}

    # Map renamed cities to OpenWeather-recognized names
    city_map = {
        "chhatrapati sambhajinagar": "Aurangabad",
        "ahilyanagar": "Ahmednagar",
        "dharashiv": "Osmanabad",
        "mumbai suburban": "Mumbai",
        "mumbai city": "Mumbai",
    }
    query_city = city_map.get(key, clean_city)

    try:
        r = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"q": f"{query_city},IN", "units": "metric", "appid": api_key},
            timeout=6,
        )
        if r.status_code == 200:
            d = r.json()
            res = {
                "available": True,
                "city": clean_city,
                "temp_c": round(d["main"]["temp"], 1),
                "humidity": d["main"]["humidity"],
                "condition": d["weather"][0]["main"] if d.get("weather") else "",
                "description": d["weather"][0]["description"].title() if d.get("weather") else "",
            }
            _WEATHER_CACHE[key] = (now, res)
            return res
    except Exception:
        pass

    return {"available": False}
