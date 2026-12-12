import os, re, json, html, requests

# ---------- 1. EDIT THIS PART FROM YOUR RESUME ----------
QUERIES = [
    "AI Engineer in Bangalore",
    "AI Engineer in Chennai",
    "Generative AI Engineer in Bangalore",
    "Generative AI Engineer in Chennai",
    "Machine Learning Engineer in Tamil Nadu",
    "Deep Learning Engineer in Kerala",
    "Software Developer Python in Bangalore",
    "Software Developer in Chennai",
    "AI Engineer remote India",
    "Machine Learning Engineer remote India",
]

SKILLS = [
    # Programming
    "python", "c++",
    # AI / ML
    "machine learning", "deep learning", "supervised learning",
    "unsupervised learning", "data preprocessing", "feature engineering",
    "model evaluation",
    # Deep Learning Frameworks
    "tensorflow", "keras", "pytorch", "cnn", "rnn", "lstm", "transformers",
    # GenAI / LLM
    "generative ai", "llm", "rag", "langchain", "langgraph",
    "prompt engineering", "fine tuning", "vector database", "embeddings",
    "huggingface",
    # NLP
    "nlp", "text classification", "named entity recognition",
    "sentiment analysis",
    # Data & Cloud
    "pandas", "numpy", "matplotlib", "scikit-learn", "fastapi", "flask",
    "docker", "git", "github", "linux",
    # Databases
    "mysql",
    # Software Development
    "oop", "data structures", "algorithms", "rest api",
    "software development", "problem solving",
]

TITLE_WORDS = [
    "ai engineer", "artificial intelligence", "machine learning",
    "ml engineer", "deep learning", "generative ai", "genai", "llm", "nlp",
    "data scientist", "python developer", "software developer",
    "software engineer", "backend developer",
]

MAX_JOBS_PER_DAY = 50
SKILLS_FOR_100_PERCENT = 10   # a job matching 10 of your skills shows 100%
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


def jsearch(query):
    if not RAPIDAPI_KEY:
        return []
    r = requests.get(
        "https://jsearch.p.rapidapi.com/search",
        headers={"X-RapidAPI-Key": RAPIDAPI_KEY,
                 "X-RapidAPI-Host": "jsearch.p.rapidapi.com"},
        params={"query": query, "page": "1", "num_pages": "1",
                "date_posted": "week"},
        timeout=30)
    r.raise_for_status()
    jobs = []
    for j in r.json().get("data", []):
        jobs.append({
            "id": "js-" + str(j.get("job_id")),
            "title": j.get("job_title", ""),
            "company": j.get("employer_name", ""),
            "location": ", ".join(filter(None, [j.get("job_city"), j.get("job_country")])),
            "link": j.get("job_apply_link", ""),
            "text": (j.get("job_description") or "")[:3000],
        })
    return jobs


def remotive():
    r = requests.get("https://remotive.com/api/remote-jobs",
                     params={"search": "machine learning"}, timeout=30)
    r.raise_for_status()
    return [{
        "id": "rm-" + str(j["id"]), "title": j["title"],
        "company": j["company_name"],
        "location": j.get("candidate_required_location", "Remote"),
        "link": j["url"], "text": (j.get("description") or "")[:3000],
    } for j in r.json().get("jobs", [])]


def arbeitnow():
    r = requests.get("https://www.arbeitnow.com/api/job-board-api", timeout=30)
    r.raise_for_status()
    return [{
        "id": "an-" + j["slug"], "title": j["title"],
        "company": j["company_name"], "location": j.get("location", ""),
        "link": j["url"], "text": (j.get("description") or "")[:3000],
    } for j in r.json().get("data", []) if j.get("remote")]


def has_skill(text, skill):
    # whole-word match, so "rag" does not match "storage" and "git" not "digital"
    pattern = r"(?<![a-z0-9+])" + re.escape(skill) + r"(?![a-z0-9+])"
    return re.search(pattern, text) is not None


def score(job):
    text = (job["title"] + " " + job["text"]).lower()
    hits = [s for s in SKILLS if has_skill(text, s)]
    percent = min(100, len(hits) * 100 // SKILLS_FOR_100_PERCENT)
    return percent, hits


def title_ok(job):
    t = job["title"].lower()
    return any(w in t for w in TITLE_WORDS)


def send(msg):
    r = requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                      json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML",
                            "disable_web_page_preview": True}, timeout=30)
    if not r.ok:
        print("Telegram error:", r.status_code, r.text)


def main():
    seen = set(json.load(open(SEEN_FILE))) if os.path.exists(SEEN_FILE) else set()

    jobs = []
    for q in QUERIES:
        try:
            jobs += jsearch(q)
        except Exception as e:
            print("jsearch error:", e)
    for fn in (remotive, arbeitnow):
        try:
            jobs += fn()
        except Exception as e:
            print(fn.__name__, "error:", e)

    fresh, ids = [], set()
    for j in jobs:
        if j["id"] in seen or j["id"] in ids or not j["link"] or not title_ok(j):
            continue
        ids.add(j["id"])
        j["score"], j["hits"] = score(j)
        fresh.append(j)

    fresh.sort(key=lambda j: j["score"], reverse=True)
    fresh = fresh[:MAX_JOBS_PER_DAY]

    if not fresh:
        send("No new matching jobs today.")
    else:
        send(f"🔔 <b>{len(fresh)} new AI jobs for you</b>")
        for j in fresh:
            skills_text = ", ".join(j["hits"][:5]) or "title match"
            send(f"<b>{html.escape(j['title'])}</b>\n"
                 f"🏢 {html.escape(j['company'])}\n"
                 f"📍 {html.escape(j['location'])}\n"
                 f"✅ Match: {j['score']}% ({html.escape(skills_text)})\n"
                 f"🔗 <a href=\"{html.escape(j['link'])}\">Apply here</a>")

    seen |= {j["id"] for j in fresh}
    json.dump(sorted(seen), open(SEEN_FILE, "w"))


if __name__ == "__main__":
    main()
