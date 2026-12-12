import os, re, json, time, html, requests
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta

# ---------- 1. TUNED FROM YOUR RESUME (edit anytime) ----------
# Target role from resume: AI Engineer / GenAI Engineer, entry level, B.Tech IT 2026
# =========================
# JOB SEARCH QUERIES
# =========================

QUERIES = [
    "AI Engineer Bangalore",
    "AI Engineer Chennai",
    "AI Engineer Tamil Nadu",
    "AI Engineer Karnataka",
    "AI Engineer India",

    "Generative AI Engineer Bangalore",
    "Generative AI Engineer Chennai",
    "Generative AI Engineer Tamil Nadu",
    "Generative AI Engineer Karnataka",
    "Generative AI Engineer India",

    "Machine Learning Engineer Bangalore",
    "Machine Learning Engineer Chennai",
    "Machine Learning Engineer Tamil Nadu",
    "Machine Learning Engineer Karnataka",
    "Machine Learning Engineer India",

    "Deep Learning Engineer Bangalore",
    "Deep Learning Engineer Chennai",
    "Deep Learning Engineer Tamil Nadu",
    "Deep Learning Engineer Karnataka",
    "Deep Learning Engineer India",

    "Junior AI Engineer India",
    "Junior Machine Learning Engineer India",
    "AI Engineer Fresher India",
    "Machine Learning Engineer Fresher India"
]


# =========================
# SKILLS MAPPING
# =========================

SKILLS = {

    # Programming
    "python": ["python"],
    "c++": ["c++"],
    "sql": ["sql"],

    # Software Development
    "git": ["git", "github"],
    "docker": ["docker"],
    "linux": ["linux"],
    "oop": ["oop", "object oriented programming"],
    "dsa": ["data structures", "algorithms"],

    # Data Science
    "numpy": ["numpy"],
    "pandas": ["pandas"],
    "matplotlib": ["matplotlib"],
    "seaborn": ["seaborn"],

    "data preprocessing": [
        "data preprocessing",
        "data cleaning",
        "feature engineering"
    ],

    "data visualization": [
        "data visualization",
        "dashboard"
    ],

    # Machine Learning
    "machine learning": [
        "machine learning",
        "ml"
    ],

    "scikit-learn": [
        "scikit-learn",
        "sklearn"
    ],

    "model evaluation": [
        "model evaluation",
        "cross validation"
    ],

    "supervised learning": [
        "supervised learning"
    ],

    "unsupervised learning": [
        "unsupervised learning"
    ],

    # Deep Learning
    "deep learning": [
        "deep learning",
        "neural networks"
    ],

    "tensorflow": [
        "tensorflow"
    ],

    "keras": [
        "keras"
    ],

    "pytorch": [
        "pytorch"
    ],

    "cnn": [
        "cnn",
        "convolutional neural network"
    ],

    "rnn": [
        "rnn",
        "recurrent neural network"
    ],

    "lstm": [
        "lstm",
        "long short term memory"
    ],

    "transformers": [
        "transformers",
        "attention mechanism"
    ],

    # Computer Vision
    "computer vision": [
        "computer vision",
        "opencv",
        "image processing",
        "image classification",
        "object detection"
    ],

    # NLP
    "nlp": [
        "nlp",
        "natural language processing",
        "sentiment analysis",
        "text classification"
    ],

    # Generative AI
    "generative ai": [
        "generative ai",
        "genai",
        "gen ai"
    ],

    "llm": [
        "llm",
        "large language models",
        "large language model",
        "foundation models"
    ],

    "prompt engineering": [
        "prompt engineering",
        "prompt design"
    ],

    "rag": [
        "rag",
        "retrieval augmented generation"
    ],

    "langchain": [
        "langchain"
    ],

    "langgraph": [
        "langgraph"
    ],

    "llamaindex": [
        "llamaindex"
    ],

    "huggingface": [
        "huggingface",
        "transformers library"
    ],

    "embeddings": [
        "embeddings",
        "vector embeddings"
    ],

    "vector database": [
        "vector database",
        "pinecone",
        "chromadb",
        "faiss",
        "weaviate"
    ],

    # Backend
    "fastapi": [
        "fastapi"
    ],

    "flask": [
        "flask"
    ],

    "api integration": [
        "api",
        "apis",
        "rest api",
        "api integration"
    ],

    # Cloud & Deployment
    "aws": [
        "aws",
        "amazon web services"
    ],

    "azure": [
        "azure"
    ],

    "mlops": [
        "mlops",
        "model deployment"
    ]
}


# =========================
# JOB TITLE FILTER
# =========================

TITLE_WORDS = [

    # AI Engineer
    "ai engineer",
    "artificial intelligence engineer",
    "ai developer",

    # Machine Learning
    "machine learning engineer",
    "ml engineer",
    "machine learning developer",

    # Deep Learning
    "deep learning engineer",

    # Generative AI
    "generative ai engineer",
    "genai engineer",
    "llm engineer",

    # NLP
    "nlp engineer",
    "nlp scientist",

    # Computer Vision
    "computer vision engineer",

    # Data Science
    "data scientist",
    "applied scientist",

    # Entry-Level Roles
    "junior ai engineer",
    "junior machine learning engineer",
    "ai intern",
    "machine learning intern"
]


# =========================

# ----- Fresher / entry-level settings -----
ENTRY_LEVEL_ONLY = True       # True = hide senior roles and jobs asking for many years
# (internships, trainee, junior and fresher roles are always kept)
MAX_EXPERIENCE_YEARS = 2      # drop jobs whose description asks for MORE than this
MAX_JOBS_PER_DAY = 100
MAX_JOB_AGE_HOURS = 200        # only jobs posted in about the last day and a half
SKILLS_FOR_100_PERCENT = 8    # a job matching 8 of your skills shows 100%
# ---------------------------------------------------------

# DO NOT PUT YOUR REAL TOKEN OR KEYS IN THIS FILE.
# Put them in secrets.env (next to this file) or in GitHub Secrets.
def load_secrets_file(path="secrets.env"):
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_secrets_file()

TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
RAPIDAPI_KEY = os.environ.get("RAPIDAPI_KEY")
if not TOKEN or not CHAT_ID:
    raise SystemExit("Missing TELEGRAM_TOKEN or TELEGRAM_CHAT_ID. "
                     "Fill them in the secrets.env file and run again.")
SEEN_FILE = "seen.json"
JSEARCH_PATHS = ["search-v2", "search"]   # JSearch moved to /search-v2; old path kept as fallback

SENIOR_RE = re.compile(r"\b(senior|sr|lead|principal|staff|manager|architect|head|director|vp|ii|iii|iv)\b")
INTERN_RE = re.compile(r"\b(intern|interns|internship|trainee|apprentice)\b")
IST = timezone(timedelta(hours=5, minutes=30))
ENTRY_WORDS = ["fresher", "freshers", "entry level", "entry-level", "junior",
               "graduate", "trainee", "intern", "0-2 years", "0 to 2 years",
               "no experience"]


# ---------- network helper: longer timeout + retries ----------
def http(method, url, retries=3, **kw):
    kw.setdefault("timeout", (15, 90))
    last = None
    for attempt in range(1, retries + 1):
        try:
            r = requests.request(method, url, **kw)
            if r.status_code == 429 and "api.telegram.org" in url:
                try:
                    wait = r.json().get("parameters", {}).get("retry_after", 5)
                except Exception:
                    wait = 5
                time.sleep(wait + 1)
                continue
            if r.status_code in (500, 502, 503, 504):
                raise requests.HTTPError(f"{r.status_code} server error")
            return r
        except requests.RequestException as e:
            last = e
            time.sleep(2 * attempt)
    raise last or RuntimeError("request failed")


# ---------- posting time ----------
def parse_iso(s):
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.timestamp()
    except Exception:
        return None


def posted_label(ts):
    days = (datetime.now(IST).date() - datetime.fromtimestamp(ts, IST).date()).days
    if days <= 0:
        return "today"
    if days == 1:
        return "yesterday"
    return datetime.fromtimestamp(ts, IST).strftime("%d %b")


# ---------- job sources ----------
def jsearch(query):
    if not RAPIDAPI_KEY:
        return []
    # ask for the last 3 days; the bot then keeps only the freshest (MAX_JOB_AGE_HOURS)
    params = {"query": query, "page": "1", "num_pages": "1", "date_posted": "3days"}
    r = None
    for path in JSEARCH_PATHS:
        r = http("GET", f"https://jsearch.p.rapidapi.com/{path}",
                 headers={"X-RapidAPI-Key": RAPIDAPI_KEY,
                          "X-RapidAPI-Host": "jsearch.p.rapidapi.com"},
                 params=params)
        if r.status_code != 404:
            break
    r.raise_for_status()
    data = r.json().get("data", [])
    if isinstance(data, dict):
        data = data.get("jobs") or data.get("results") or []
    left = r.headers.get("x-ratelimit-requests-remaining")
    print(f"JSearch '{query}': {len(data)} jobs (HTTP {r.status_code}, requests left: {left})")
    if not data:
        print("   JSearch said:", r.text[:300].replace("\n", " "))
    jobs = []
    for j in data:
        jobs.append({
            "id": "js-" + str(j.get("job_id")),
            "title": j.get("job_title", ""),
            "company": j.get("employer_name", ""),
            "location": ", ".join(filter(None, [j.get("job_city"), j.get("job_country")])),
            "link": j.get("job_apply_link", ""),
            "text": (j.get("job_description") or "")[:4000],
            "posted": j.get("job_posted_at_timestamp")
                      or parse_iso(j.get("job_posted_at_datetime_utc")),
        })
    return jobs


def remotive():
    r = http("GET", "https://remotive.com/api/remote-jobs",
             params={"search": "machine learning"})
    r.raise_for_status()
    return [{
        "id": "rm-" + str(j["id"]), "title": j["title"],
        "company": j["company_name"],
        "location": j.get("candidate_required_location", "Remote"),
        "link": j["url"], "text": (j.get("description") or "")[:4000],
        "posted": parse_iso(j.get("publication_date")),
    } for j in r.json().get("jobs", [])]


def arbeitnow():
    r = http("GET", "https://www.arbeitnow.com/api/job-board-api")
    r.raise_for_status()
    return [{
        "id": "an-" + j["slug"], "title": j["title"],
        "company": j["company_name"], "location": j.get("location", ""),
        "link": j["url"], "text": (j.get("description") or "")[:4000],
        "posted": j.get("created_at"),
    } for j in r.json().get("data", []) if j.get("remote")]


# ---------- filtering and scoring ----------
def has_word(text, word):
    # whole-word match, so "rag" does not match "storage" and "git" not "digital"
    pattern = r"(?<![a-z0-9+])" + re.escape(word) + r"(?![a-z0-9+])"
    return re.search(pattern, text) is not None


def min_experience(text):
    """Lowest 'N years' figure that appears next to the word experience, else None."""
    found = []
    pat = r"(\d{1,2})\s*(?:\+|(?:-|\u2013|to)\s*\d{1,2})?\s*(?:years?|yrs?)"
    for m in re.finditer(pat, text):
        window = text[max(0, m.start() - 60): m.end() + 60]
        if "experience" in window or " exp" in window:
            found.append(int(m.group(1)))
    return min(found) if found else None


def entry_ok(job):
    title = job["title"].lower()
    if INTERN_RE.search(title) or "junior" in title or "fresher" in title:
        job["min_exp"] = None
        return True
    if SENIOR_RE.search(title):
        return False
    exp = min_experience(job["text"].lower())
    job["min_exp"] = exp
    return exp is None or exp <= MAX_EXPERIENCE_YEARS


def score(job):
    text = (job["title"] + " " + job["text"]).lower()
    hits = [name for name, aliases in SKILLS.items()
            if any(has_word(text, a) for a in aliases)]
    percent = min(100, len(hits) * 100 // SKILLS_FOR_100_PERCENT)
    return percent, hits


def title_ok(job):
    t = job["title"].lower()
    return any(has_word(t, w) for w in TITLE_WORDS)


# ---------- telegram ----------
def send(msg):
    try:
        r = http("POST", f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                 json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML",
                       "disable_web_page_preview": True})
        if not r.ok:
            print("Telegram error:", r.status_code, r.text)
        return r.ok
    except Exception as e:
        print("Telegram send failed:", e)
        return False


def save_seen(seen):
    json.dump(sorted(seen), open(SEEN_FILE, "w"))


def main():
    seen = set(json.load(open(SEEN_FILE))) if os.path.exists(SEEN_FILE) else set()

    def safe_jsearch(q):
        try:
            return jsearch(q)
        except Exception as e:
            print("jsearch error:", e)
            return []

    jobs = []
    with ThreadPoolExecutor(max_workers=3) as pool:   # 3 searches at once = faster
        for result in pool.map(safe_jsearch, QUERIES):
            jobs += result
    for fn in (remotive, arbeitnow):
        try:
            jobs += fn()
        except Exception as e:
            print(fn.__name__, "error:", e)

    fresh, ids = [], set()
    for j in jobs:
        if j["id"] in seen or j["id"] in ids or not j["link"] or not title_ok(j):
            continue
        j["min_exp"] = None
        ts = j.get("posted")
        if MAX_JOB_AGE_HOURS and ts and (time.time() - ts) / 3600 > MAX_JOB_AGE_HOURS:
            continue                      # too old: not a newly posted job
        if ENTRY_LEVEL_ONLY and not entry_ok(j):
            continue
        ids.add(j["id"])
        j["score"], j["hits"] = score(j)
        low = (j["title"] + " " + j["text"]).lower()
        j["entry"] = any(has_word(low, w) for w in ENTRY_WORDS)
        j["intern"] = bool(INTERN_RE.search(j["title"].lower()))
        fresh.append(j)

    # fresher-friendly jobs first, then best skill match
    fresh.sort(key=lambda j: (j["entry"], j["score"]), reverse=True)
    fresh = fresh[:MAX_JOBS_PER_DAY]

    if not fresh:
        send("No new matching jobs today.")
        save_seen(seen)
        return

    send(f"🔔 <b>{len(fresh)} new AI jobs for you</b>")
    sent, failures = 0, 0
    for j in fresh:
        skills_text = ", ".join(j["hits"][:5]) or "title match"
        lines = [f"<b>{html.escape(j['title'])}</b>",
                 f"🏢 {html.escape(j['company'])}",
                 f"📍 {html.escape(j['location'])}"]
        if j.get("posted"):
            lines.append(f"🕒 Posted: {posted_label(j['posted'])}")
        if j["intern"]:
            lines.append("📌 Internship")
        elif j["entry"]:
            lines.append("🎓 Fresher / entry-level friendly")
        if j["min_exp"] is not None:
            lines.append(f"🧑‍💻 Experience mentioned: {j['min_exp']}+ yrs")
        lines.append(f"✅ Match: {j['score']}% ({html.escape(skills_text)})")
        lines.append(f"🔗 <a href=\"{html.escape(j['link'])}\">Apply here</a>")

        if send("\n".join(lines)):
            sent += 1
            failures = 0
            seen.add(j["id"])      # only mark as seen when it really reached you
            save_seen(seen)
        else:
            failures += 1
            if failures >= 3:
                print("Telegram keeps failing. Stopping; unsent jobs will come tomorrow.")
                break
        time.sleep(1.1)            # avoid Telegram flood limits

    print(f"Done. Sent {sent} of {len(fresh)} jobs.")


if __name__ == "__main__":
    main()
