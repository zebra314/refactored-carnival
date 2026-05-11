import os
import sys
import random
from pathlib import Path
import requests
from zoneinfo import ZoneInfo
from datetime import datetime, timedelta
import urllib
from dotenv import load_dotenv

load_dotenv()

WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")
EMAIL = os.getenv("USER_EMAIL")

BASE_DIR = Path(__file__).resolve().parent
SEEN_FILE = BASE_DIR / "seen_papers.txt"

CONF_TOPIC_MAP = {
    "NeurIPS": [
        "Reinforcement Learning", "Differential Privacy", "Flow Matching",
        "Diffusion Models", "Safe RL", "Federated Learning", ""
    ],
    "ICML": [
        "Reinforcement Learning", "Differential Privacy", "Flow Matching",
        "Offline RL", "Optimization", ""
    ],
    "ICLR": [
        "Reinforcement Learning", "Flow Matching", "Diffusion Models",
        "Representation Learning", ""
    ],
    "ICRA": [
        "Robotics", "Sim2Real", "Imitation Learning", "Embodied AI",
        "Vision-Language Models", ""
    ],
    "IROS": [
        "Robotics", "Sim2Real", "Reinforcement Learning",
        "Legged Locomotion", "Motion Planning", ""
    ],
    "RSS": [
        "Robotics", "Sim2Real", "Imitation Learning", "Dexterous Manipulation", ""
    ],
    "CoRL": [
        "Reinforcement Learning", "Imitation Learning", "Sim2Real",
        "Robot Learning", "Embodied AI", "Offline RL", ""
    ]
}

ALL_UNIQUE_TOPICS = list(set(topic for topics in CONF_TOPIC_MAP.values() for topic in topics))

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
    base_url = "https://api.openalex.org/works"
    filters = ["locations.is_oa:true"]
    today = datetime.now()

    if strategy == "morning":
        topic = random.choice(ALL_UNIQUE_TOPICS)

        start_date = (today - timedelta(days=30)).strftime("%Y-%m-%d")
        filters.append("locations.source.id:S4306400194")
        filters.append(f"from_publication_date:{start_date}")
        sort_param = "publication_date:desc"
        display_mode = f"arXiv New -> {topic}"

        search_query = topic

    elif strategy == "noon":
        conf = random.choice(list(CONF_TOPIC_MAP.keys()))
        topic = random.choice(CONF_TOPIC_MAP[conf])

        start_date = (today - timedelta(days=1460)).strftime("%Y-%m-%d")
        end_date = (today - timedelta(days=730)).strftime("%Y-%m-%d")

        filters.append(f"from_publication_date:{start_date}")
        filters.append(f"to_publication_date:{end_date}")
        filters.append("cited_by_count:>50")

        sort_param = "cited_by_count:desc"

        # Handle empty topic (broad search)
        if not topic:
            search_query = f'"{conf}"'
            display_mode = f"{conf} Classic -> All Topics"
        else:
            search_query = f'"{topic}" "{conf}"'
            display_mode = f"{conf} Classic -> {topic}"

    elif strategy == "evening":
        conf = random.choice(list(CONF_TOPIC_MAP.keys()))
        topic = random.choice(CONF_TOPIC_MAP[conf])

        start_date = (today - timedelta(days=365)).strftime("%Y-%m-%d")

        filters.append(f"from_publication_date:{start_date}")
        filters.append("cited_by_count:>10")

        sort_param = "cited_by_count:desc"

        # Handle empty topic (broad search)
        if not topic:
            search_query = f'"{conf}"'
            display_mode = f"{conf} Trending -> All Topics"
        else:
            search_query = f'"{topic}" "{conf}"'
            display_mode = f"{conf} Trending -> {topic}"

    filter_str = ",".join(filters)
    encoded_search = urllib.parse.quote(search_query)

    url = f"{base_url}?mailto={EMAIL}&filter={filter_str}&search={encoded_search}&sort={sort_param}&per-page=50"
    topic = topic if topic else "All Topics"

    return url, topic, display_mode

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
    strategy = None

    # 1. Check for manual override via command line argument
    if len(sys.argv) == 2:
        arg = sys.argv[1]
        if arg in ["morning", "noon", "evening"]:
            strategy = arg
        else:
            print(f"Invalid argument '{arg}'. Use: morning, noon, or evening.")
            sys.exit(1)

    # 2. Automatic time-based execution (Taiwan Timezone)
    else:
        tz_taiwan = ZoneInfo("Asia/Taipei")
        current_hour = datetime.now(tz_taiwan).hour

        if current_hour == 7:
            strategy = "morning"
        elif current_hour == 12:
            strategy = "noon"
        elif current_hour == 18:
            strategy = "evening"
        else:
            # Exit gracefully if the cron job runs at an unexpected hour
            print(f"Current hour in Taiwan is {current_hour}. No execution scheduled.")
            sys.exit(0)

    # 3. Execute the matched strategy
    fetch_and_send(strategy)
