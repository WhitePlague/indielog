"""수집 스크립트의 규칙 검사. 네트워크를 쓰지 않는다.

실행: python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import collect  # noqa: E402


class LinkTest(unittest.TestCase):
    def test_link_types(self):
        cases = {
            "https://store.steampowered.com/app/4150720/Name/": "steam",
            "https://indiegames.gg/ski-e-o": "indiegames",
            "https://evertides.itch.io/when-twilight-strikes/devlog/1": "itch",
            "https://www.youtube.com/@Steam": "youtube",
            "https://discord.gg/abc": "discord",
            "https://store.onstove.com/ko/games/1": "stove",
            "https://x.com/someone": "x",
            "https://example.com/game": "other",
        }
        for url, expected in cases.items():
            self.assertEqual(collect.classify_link(url)["type"], expected, url)

    def test_link_details(self):
        self.assertEqual(collect.classify_link("https://store.steampowered.com/app/4150720/")["appid"], "4150720")
        itch = collect.classify_link("https://evertides.itch.io/when-twilight-strikes/devlog/1")
        self.assertEqual(itch["url"], "https://evertides.itch.io/when-twilight-strikes")
        channel = collect.classify_link("https://www.youtube.com/channel/UChmZ6QbxgHlmX3ISIHxIpQQ")
        self.assertEqual(channel["channelId"], "UChmZ6QbxgHlmX3ISIHxIpQQ")

    def test_game_id(self):
        entry = {"links": ["https://store.steampowered.com/app/4150720/"]}
        self.assertEqual(collect.derive_game_id(entry), "steam-4150720")
        self.assertEqual(collect.derive_game_id({**entry, "id": "mine"}), "mine")


class StatusTest(unittest.TestCase):
    def details(self, coming_soon, genre_ids, date=""):
        return {
            "release_date": {"coming_soon": coming_soon, "date": date},
            "genres": [{"id": genre_id, "description": "x"} for genre_id in genre_ids],
        }

    def test_steam_status(self):
        self.assertEqual(collect.steam_status(self.details(True, ["23"])), collect.UPCOMING)
        self.assertEqual(collect.steam_status(self.details(True, ["70"])), collect.UPCOMING)
        self.assertEqual(collect.steam_status(self.details(False, ["23", "70"])), collect.EARLY_ACCESS)
        self.assertEqual(collect.steam_status(self.details(False, ["23"])), collect.RELEASED)

    def test_only_exact_dates(self):
        self.assertEqual(collect.parse_korean_date("2026년 12월 8일"), "2026-12-08")
        for vague in ("2026년 4분기", "2026년 12월", "2026년", "출시 예정", "", None):
            self.assertIsNone(collect.parse_korean_date(vague))

    def test_decide_status(self):
        steam = [{"type": "steam"}]
        game = {"meta": {"steam": {"status": collect.EARLY_ACCESS}}}
        self.assertEqual(collect.decide_status({}, game, steam), collect.EARLY_ACCESS)
        self.assertEqual(collect.decide_status({}, game, [{"type": "itch"}]), collect.IN_DEV)
        self.assertEqual(collect.decide_status({"status": collect.RELEASED}, game, steam), collect.RELEASED)


class LogTest(unittest.TestCase):
    def test_only_developer_announcements(self):
        news = [
            {"gid": "1", "feedname": "steam_community_announcements", "date": 1796000000,
             "title": "Dev", "contents": "[b]Hello[/b] [img]{STEAM_CLAN_IMAGE}/a.png[/img] world", "url": "u"},
            {"gid": "2", "feedname": "SteamDB", "date": 1796000001, "title": "Auto", "contents": "", "url": "u"},
        ]
        logs = collect.steam_news_to_logs(news)
        self.assertEqual([log["id"] for log in logs], ["steam:1"])
        self.assertEqual(logs[0]["summary"], "Hello world")

    def test_summary_is_short(self):
        self.assertLessEqual(len(collect.summarize("가" * 1000)), collect.SUMMARY_LENGTH + 1)

    def test_merge_keeps_old_and_dedupes(self):
        old = [{"id": "a", "date": "2026-01-01T00:00:00Z"}, {"id": "b", "date": "2026-01-02T00:00:00Z"}]
        new = [{"id": "b", "date": "2026-01-02T00:00:00Z"}, {"id": "c", "date": "2026-01-03T00:00:00Z"}]
        self.assertEqual([log["id"] for log in collect.merge_logs(old, new)], ["c", "b", "a"])

    def test_release_log_added_once(self):
        game = {"logs": [], "releaseDate": "2026-12-08"}
        links = [{"type": "steam", "url": "s"}]
        collect.add_release_log(game, links, "now")
        collect.add_release_log(game, links, "now")
        self.assertEqual(len(game["logs"]), 1)
        self.assertEqual(game["logs"][0]["date"], "2026-12-08T00:00:00Z")


if __name__ == "__main__":
    unittest.main()
