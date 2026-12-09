"""IndieLog 수집 스크립트.

games.json(목록 파일)을 읽어 게임 정보와 제작 로그를 모으고
data/indielog.json(결과 파일)에 저장한다. 표준 라이브러리만 쓴다.

실행: python scripts/collect.py
"""
import argparse
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

# ---- 설정 ----
ROOT = Path(__file__).resolve().parent.parent
LIST_FILE = ROOT / "games.json"
DATA_FILE = ROOT / "data" / "indielog.json"
USER_AGENT = "Mozilla/5.0 (compatible; IndieLogCollector/1.0)"
REQUEST_GAP_SECONDS = 1.0
TIMEOUT_SECONDS = 20
SUMMARY_LENGTH = 140
STEAM_NEWS_COUNT = 30
STEAM_ANNOUNCEMENT_FEED = "steam_community_announcements"
STEAM_EARLY_ACCESS_GENRE_ID = "70"

IN_DEV = "제작 중"
UPCOMING = "출시 예정"
EARLY_ACCESS = "얼리 액세스"
RELEASED = "출시됨"
STATUSES = (IN_DEV, UPCOMING, EARLY_ACCESS, RELEASED)

# 정보가 겹치면 앞쪽 소스를 우선한다.
META_PRIORITY = ("steam", "indiegames", "itch")
META_FIELDS = ("name", "description", "cover", "genres", "developers")

ATOM = {
    "a": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}


# ---- 공통 도구 ----
_last_request = [0.0]


def fetch(url):
    """URL을 받아 문자열로 돌려준다. 호출 사이에 간격을 둔다."""
    wait = REQUEST_GAP_SECONDS - (time.monotonic() - _last_request[0])
    if wait > 0:
        time.sleep(wait)
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept-Language": "ko,en;q=0.8"}
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return response.read().decode("utf-8", "replace")
    finally:
        _last_request[0] = time.monotonic()


def iso_utc(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def clean_text(text):
    """BBCode, HTML 태그, 이미지 표기를 걷어내고 한 줄로 만든다."""
    text = re.sub(r"\[img\].*?\[/img\]", " ", text or "", flags=re.S | re.I)
    text = re.sub(r"\{STEAM_CLAN_IMAGE\}\S*", " ", text)
    text = re.sub(r"\[/?[a-zA-Z*][^\]]*\]", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def summarize(text):
    """원문을 복제하지 않도록 앞부분만 남긴다."""
    text = clean_text(text)
    if len(text) <= SUMMARY_LENGTH:
        return text
    return text[:SUMMARY_LENGTH].rstrip() + "…"


def merge_logs(old_logs, new_logs):
    """이전 항목은 남기고, 같은 id는 새 값으로 바꾼다. 최신순으로 정렬한다."""
    by_id = {log["id"]: log for log in old_logs}
    by_id.update({log["id"]: log for log in new_logs})
    return sorted(by_id.values(), key=lambda log: log["date"], reverse=True)


# ---- 링크 판별 ----
def classify_link(url):
    url = url.strip()
    parsed = urllib.parse.urlparse(url)
    host = parsed.netloc.lower().removeprefix("www.")
    parts = [part for part in parsed.path.split("/") if part]
    link = {"type": "other", "url": url}
    if host == "store.steampowered.com" and parts[:1] == ["app"] and len(parts) > 1 and parts[1].isdigit():
        link.update(type="steam", appid=parts[1])
    elif host == "indiegames.gg" and parts:
        link.update(type="indiegames", slug=parts[0])
    elif host.endswith(".itch.io") and parts:
        link.update(type="itch", url=f"https://{host}/{parts[0]}")
    elif host in ("youtube.com", "m.youtube.com") and parts:
        link.update(type="youtube")
        if parts[0] == "channel" and len(parts) > 1:
            link["channelId"] = parts[1]
    elif host in ("discord.gg", "discord.com"):
        link["type"] = "discord"
    elif host.endswith("onstove.com"):
        link["type"] = "stove"
    elif host in ("x.com", "twitter.com"):
        link["type"] = "x"
    return link


def derive_game_id(entry):
    if entry.get("id"):
        return entry["id"]
    link = classify_link(entry["links"][0])
    if link["type"] == "steam":
        return f"steam-{link['appid']}"
    if link["type"] == "indiegames":
        return f"indiegames-{link['slug']}"
    slug = re.sub(r"^https?://", "", link["url"].lower())
    return re.sub(r"[^a-z0-9]+", "-", slug).strip("-")


# ---- Steam ----
def parse_korean_date(text):
    """'2026년 12월 8일'처럼 날짜가 확정된 경우에만 YYYY-MM-DD를 돌려준다."""
    match = re.fullmatch(r"(\d{4})년 (\d{1,2})월 (\d{1,2})일", (text or "").strip())
    if not match:
        return None
    year, month, day = (int(part) for part in match.groups())
    return f"{year:04d}-{month:02d}-{day:02d}"


def steam_status(details):
    if (details.get("release_date") or {}).get("coming_soon"):
        return UPCOMING
    genre_ids = {str(genre.get("id")) for genre in details.get("genres") or []}
    return EARLY_ACCESS if STEAM_EARLY_ACCESS_GENRE_ID in genre_ids else RELEASED


def steam_meta(details):
    genres = [
        genre["description"]
        for genre in details.get("genres") or []
        if str(genre.get("id")) != STEAM_EARLY_ACCESS_GENRE_ID
    ]
    return {
        "name": details.get("name"),
        "description": clean_text(details.get("short_description")),
        "cover": details.get("header_image"),
        "genres": genres,
        "developers": details.get("developers") or [],
        "status": steam_status(details),
        "releaseDate": parse_korean_date((details.get("release_date") or {}).get("date")),
    }


def fetch_steam_meta(appid):
    url = f"https://store.steampowered.com/api/appdetails?appids={appid}&l=koreana"
    entry = (json.loads(fetch(url)) or {}).get(str(appid)) or {}
    if not entry.get("success"):
        raise ValueError("Steam 앱 상세 응답에 데이터가 없음")
    return steam_meta(entry["data"])


def steam_news_to_logs(news_items):
    """개발자 공지만 로그로 바꾼다."""
    logs = []
    for item in news_items:
        if item.get("feedname") != STEAM_ANNOUNCEMENT_FEED:
            continue
        logs.append({
            "id": f"steam:{item['gid']}",
            "source": "steam",
            "kind": "announcement",
            "date": iso_utc(datetime.fromtimestamp(item["date"], timezone.utc)),
            "title": clean_text(item.get("title")),
            "summary": summarize(item.get("contents")),
            "url": item.get("url"),
        })
    return logs


def fetch_steam_logs(appid):
    url = (
        "https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/"
        f"?appid={appid}&count={STEAM_NEWS_COUNT}"
    )
    return steam_news_to_logs(json.loads(fetch(url))["appnews"]["newsitems"])


# ---- 유튜브 ----
def resolve_channel_id(channel_url):
    page = fetch(channel_url)
    match = re.search(
        r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"', page
    )
    if not match:
        raise ValueError("유튜브 채널 ID를 찾지 못함")
    return match.group(1)


def youtube_feed_to_logs(feed_xml):
    logs = []
    for entry in ET.fromstring(feed_xml).findall("a:entry", ATOM):
        link = entry.find("a:link[@rel='alternate']", ATOM).get("href")
        thumbnail = entry.find("media:group/media:thumbnail", ATOM)
        published = datetime.fromisoformat(entry.findtext("a:published", namespaces=ATOM))
        logs.append({
            "id": f"youtube:{entry.findtext('yt:videoId', namespaces=ATOM)}",
            "source": "youtube",
            "kind": "shorts" if "/shorts/" in link else "video",
            "date": iso_utc(published),
            "title": clean_text(entry.findtext("a:title", namespaces=ATOM)),
            "summary": summarize(entry.findtext("media:group/media:description", namespaces=ATOM)),
            "url": link,
            "thumbnail": thumbnail.get("url") if thumbnail is not None else None,
        })
    return logs


def fetch_youtube_logs(link, cache):
    """채널 ID는 한 번 찾아 cache에 저장해 두고 다시 쓴다."""
    channel_id = link.get("channelId") or cache.get(link["url"])
    if not channel_id:
        channel_id = resolve_channel_id(link["url"])
        cache[link["url"]] = channel_id
    feed = fetch(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}")
    return youtube_feed_to_logs(feed)


# ---- itch.io ----
def read_meta_tag(page, key):
    match = re.search(rf'<meta (?:property|name)="{re.escape(key)}" content="([^"]*)"', page)
    return html.unescape(match.group(1)) if match else None


def fetch_itch_meta(project_url):
    page = fetch(project_url)
    data = json.loads(fetch(project_url + "/data.json"))
    authors = [author["name"] for author in data.get("authors") or []]
    name = data.get("title") or read_meta_tag(page, "twitter:title") or ""
    for author in authors:
        name = name.removesuffix(f" by {author}")
    return {
        "name": name or None,
        "description": read_meta_tag(page, "og:description"),
        "cover": read_meta_tag(page, "og:image"),
        "genres": [],
        "developers": authors,
    }


def itch_feed_to_logs(feed_xml):
    logs = []
    for item in ET.fromstring(feed_xml).findall("channel/item"):
        link = item.findtext("link")
        logs.append({
            "id": f"itch:{item.findtext('guid') or link}",
            "source": "itch",
            "kind": "devlog",
            "date": iso_utc(parsedate_to_datetime(item.findtext("pubDate"))),
            "title": clean_text(item.findtext("title")),
            "summary": summarize(item.findtext("description")),
            "url": link,
        })
    return logs


def fetch_itch_logs(project_url):
    return itch_feed_to_logs(fetch(project_url + "/devlog.rss"))


# ---- indiegames.gg ----
def fetch_indiegames_meta(slug):
    data = json.loads(fetch(f"https://indiegames.gg/api/v1/games/{urllib.parse.quote(slug)}"))
    return {
        "name": data.get("name"),
        "description": data.get("tagline") or data.get("description"),
        "cover": data.get("coverUrl"),
        "genres": data.get("categories") or [],
        "developers": [],
        "steamUrl": (data.get("stores") or {}).get("steam"),
    }


# ---- 게임 한 개 조립 ----
def run_source(game, key, now, action):
    """소스 하나를 수집한다. 실패하면 이전 저장값을 그대로 두고 오류만 기록한다."""
    state = game["sources"].setdefault(key, {})
    state["lastChecked"] = now
    try:
        action()
        state["lastSuccess"] = now
        state.pop("error", None)
    except Exception as error:  # 한 소스의 실패가 전체 수집을 멈추지 않게 한다.
        state["error"] = f"{type(error).__name__}: {error}"[:200]
        print(f"  ! {key} 수집 실패: {state['error']}")


def build_links(entry, game):
    """목록 파일의 링크에, indiegames.gg가 알려 준 Steam 링크를 보탠다."""
    links = [classify_link(url) for url in entry["links"]]
    steam_url = (game["meta"].get("indiegames") or {}).get("steamUrl")
    if steam_url and not any(link["type"] == "steam" for link in links):
        found = classify_link(steam_url)
        if found["type"] == "steam":
            links.append({**found, "auto": True})
    return links


def collect_sources(game, links, now):
    def save_meta(key, fetcher, argument):
        game["meta"][key] = fetcher(argument)

    def add_logs(fetcher, *arguments):
        game["logs"] = merge_logs(game["logs"], fetcher(*arguments))

    for link in links:
        kind = link["type"]
        if kind == "steam":
            run_source(game, "steam", now, lambda: save_meta("steam", fetch_steam_meta, link["appid"]))
            run_source(game, "steamNews", now, lambda: add_logs(fetch_steam_logs, link["appid"]))
        elif kind == "itch":
            run_source(game, "itch", now, lambda: save_meta("itch", fetch_itch_meta, link["url"]))
            run_source(game, "itchDevlog", now, lambda: add_logs(fetch_itch_logs, link["url"]))
        elif kind == "youtube":
            run_source(game, "youtube", now, lambda: add_logs(fetch_youtube_logs, link, game["cache"]))


def decide_status(entry, game, links):
    if entry.get("status"):
        return entry["status"]
    if not any(link["type"] == "steam" for link in links):
        return IN_DEV
    return (game["meta"].get("steam") or {}).get("status") or UPCOMING


def apply_meta(entry, game):
    for field in META_FIELDS:
        values = [(game["meta"].get(source) or {}).get(field) for source in META_PRIORITY]
        game[field] = next((value for value in values if value), None)
    if entry.get("name"):
        game["name"] = entry["name"]
    game["name"] = game["name"] or game["id"]
    game["genres"] = game["genres"] or []
    game["developers"] = game["developers"] or []


def add_release_log(game, links, now):
    """정식 출시가 되면 타임라인에 '출시됨' 항목을 한 번만 남긴다."""
    if any(log["id"] == "release" for log in game["logs"]):
        return
    date = f"{game['releaseDate']}T00:00:00Z" if game.get("releaseDate") else now
    steam = next((link for link in links if link["type"] == "steam"), links[0])
    release = {
        "id": "release", "source": "indielog", "kind": "release", "date": date,
        "title": RELEASED, "summary": "", "url": steam["url"],
    }
    game["logs"] = merge_logs(game["logs"], [release])


def collect_game(entry, previous, now):
    game = previous or {"logs": [], "sources": {}, "meta": {}, "cache": {}}
    game["id"] = derive_game_id(entry)
    # 마지막 수집에 실패한 소스가 있으면 보관함 게임도 한 번 더 수집한다.
    has_error = any(state.get("error") for state in game["sources"].values())
    stays_archived = (
        game.get("archived") and entry.get("status") in (None, RELEASED) and not has_error
    )
    if not stays_archived:
        for link in (classify_link(url) for url in entry["links"]):
            if link["type"] == "indiegames":
                run_source(game, "indiegames", now,
                           lambda: game["meta"].__setitem__("indiegames", fetch_indiegames_meta(link["slug"])))
    links = build_links(entry, game)
    if stays_archived:
        print("  보관함 게임: 수집 건너뜀")
    else:
        collect_sources(game, links, now)
        game["lastChecked"] = now
    game["links"] = links
    apply_meta(entry, game)
    game["status"] = decide_status(entry, game, links)
    game["releaseDate"] = (game["meta"].get("steam") or {}).get("releaseDate")
    game["archived"] = game["status"] == RELEASED
    if game["archived"]:
        add_release_log(game, links, now)
    return game


# ---- 파일 읽기/쓰기 ----
def load_list(path):
    entries = json.loads(path.read_text(encoding="utf-8"))["games"]
    seen = set()
    for number, entry in enumerate(entries, 1):
        if not entry.get("links"):
            raise ValueError(f"{number}번째 게임에 links가 없습니다.")
        if entry.get("status") and entry["status"] not in STATUSES:
            raise ValueError(f"{number}번째 게임의 status는 {STATUSES} 중 하나여야 합니다.")
        game_id = derive_game_id(entry)
        if game_id in seen:
            raise ValueError(f"같은 게임이 두 번 등록됐습니다: {game_id}")
        seen.add(game_id)
    return entries


def load_previous(path):
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {game["id"]: game for game in data.get("games", [])}


def save_data(path, games, now):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps({"generatedAt": now, "games": games}, ensure_ascii=False, indent=1)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(text + "\n", encoding="utf-8")
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description="IndieLog 수집")
    parser.add_argument("--list", type=Path, default=LIST_FILE, help="목록 파일")
    parser.add_argument("--out", type=Path, default=DATA_FILE, help="결과 파일")
    arguments = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    entries = load_list(arguments.list)
    previous = load_previous(arguments.out)
    now = iso_utc(datetime.now(timezone.utc))
    games = []
    for entry in entries:
        game_id = derive_game_id(entry)
        print(f"- {game_id}")
        game = collect_game(entry, previous.get(game_id), now)
        print(f"  {game['name']} / {game['status']} / 로그 {len(game['logs'])}개")
        games.append(game)
    save_data(arguments.out, games, now)
    failed = sum(1 for game in games for state in game["sources"].values() if state.get("error"))
    print(f"완료: 게임 {len(games)}개, 실패한 소스 {failed}개 → {arguments.out}")


if __name__ == "__main__":
    main()
