import os
import sys
import random
from pathlib import Path
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")
EMAIL = os.getenv("USER_EMAIL")

BASE_DIR = Path(__file__).resolve().parent
SEEN_FILE = BASE_DIR / "seen_papers.txt"

POOLS = {
    "category": ["Reinforcement Learning", "Differential Privacy", "Robotics", "Flow Matching", ],
    "keyword": ["Large Language Model", "Transformer", "Reinforcement Learning"]
}

def load_seen():
    if not SEEN_FILE.exists():
        return set()
    with open(SEEN_FILE, "r") as f:
        return set(f.read().splitlines())

def save_seen(paper_id):
    with open(SEEN_FILE, "a") as f:
        f.write(f"{paper_id}\n")

def reconstruct_abstract(inverted_index):
    if not inverted_index:
        return "N/A"

    word_positions = []
    for word, positions in inverted_index.items():
        for pos in positions:
            word_positions.append((pos, word))

    word_positions.sort(key=lambda x: x[0])
    full_text = " ".join([w[1] for w in word_positions])

    return full_text[:300] + "..." if len(full_text) > 300 else full_text

def build_query_url(strategy):
    pool_type = random.choice(list(POOLS.keys()))
    search_term = random.choice(POOLS[pool_type])

    base_url = "https://api.openalex.org/works"

    # 移除原本的 has_doi:true，改為最基礎的開放獲取即可
    filters = ["locations.is_oa:true"]

    today = datetime.now()

    if strategy == "morning":
        # 早上策略：最新發表。
        # 為了避免抓到剛發布的垃圾期刊，強制限定來源為 arXiv (S4306400194)
        filters.append("locations.source.id:S4306400194")
        sort_param = "publication_date:desc"

    elif strategy == "noon":
        # 中午策略：近三年高引。
        # 經典大作。加入「引用數 > 20」底線，讓學術界幫你過濾品質
        start_date = (today - timedelta(days=1095)).strftime("%Y-%m-%d")
        end_date = (today - timedelta(days=730)).strftime("%Y-%m-%d")
        filters.append(f"from_publication_date:{start_date}")
        filters.append(f"to_publication_date:{end_date}")
        filters.append("cited_by_count:>20")
        sort_param = "cited_by_count:desc"

    elif strategy == "evening":
        # 晚上策略：近半年熱門。
        # 短期內能累積引用代表是熱門趨勢。加入「引用數 > 5」底線
        start_date = (today - timedelta(days=180)).strftime("%Y-%m-%d")
        filters.append(f"from_publication_date:{start_date}")
        filters.append("cited_by_count:>5")
        sort_param = "cited_by_count:desc"

    filter_str = ",".join(filters)

    url = f"{base_url}?mailto={EMAIL}&filter={filter_str}&search={search_term}&sort={sort_param}&per-page=50"

    return url, pool_type, search_term

def fetch_and_send(strategy):
    try:
        url, pool_type, search_term = build_query_url(strategy)
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()

        seen = load_seen()
        candidates = [
            work for work in data.get("results", [])
            if work.get("id") not in seen
        ]

        if not candidates:
            return

        selected = random.choice(candidates)
        paper_id = selected.get("id")
        title = selected.get("title", "Unknown Title")
        doi = selected.get("doi", "No URL")
        abstract = reconstruct_abstract(selected.get("abstract_inverted_index"))

        embed = {
            "title": title,
            "url": doi,
            "description": f"**Strategy:** {strategy.capitalize()}\n**Mode:** {pool_type} -> {search_term}\n\n{abstract}",
            "color": 3447003
        }

        payload = {"embeds": [embed]}
        requests.post(WEBHOOK_URL, json=payload, timeout=10)

        save_seen(paper_id)

    except Exception as e:
        print(f"[{datetime.now()}] Error ({strategy}): {e}")

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ["morning", "noon", "evening"]:
        sys.exit(1)

    fetch_and_send(sys.argv[1])
