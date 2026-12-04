"""How a finished episode is matched, with Kodi and the Refract API replaced by stand-ins.

Run from the repository root: python3 -m unittest discover tests
"""
import os
import sys
import types
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "service.refract"))

xbmc = types.ModuleType("xbmc")
xbmc.Player = type("Player", (), {"__init__": lambda self: None})
xbmc.LOGINFO, xbmc.LOGWARNING = 1, 2
sys.modules["xbmc"] = xbmc

api = types.ModuleType("resources.lib.api")
api.answers = {}
api.marked = []
api.searches = []
api.new_idempotency_key = lambda: "key"


def _search(id_type, external_id, kind, season=None, number=None, numbering=None):
    key = (id_type, str(external_id), kind, season, number, numbering)
    api.searches.append(key)
    return api.answers.get(key, [])


api.search = _search
api.mark_episode = lambda refract_id, season, number: api.marked.append((refract_id, season, number))
sys.modules["resources.lib.api"] = api

kodi = types.ModuleType("resources.lib.kodi")
kodi.show_ids = {}
kodi.jsonrpc = lambda method, params: {"tvshowdetails": {"uniqueid": kodi.show_ids.get(params["tvshowid"], {})}}
sys.modules["resources.lib.kodi"] = kodi

from resources.lib import player  # noqa: E402


def found(refract, title, season, number, ids=None, original_title=None):
    show = {"ids": dict(ids or {}, refract=refract), "title": title, "original_title": original_title or title}
    return {"type": "episode", "show": show, "episode": {"season": season, "number": number}}


def playing(uniqueid, season, episode, showtitle="", tvshowid=-1, show_uniqueid=None):
    if show_uniqueid is not None:
        kodi.show_ids[tvshowid] = show_uniqueid
    return player.Playing({"type": "episode", "uniqueid": uniqueid, "season": season, "episode": episode,
                           "showtitle": showtitle, "tvshowid": tvshowid, "label": "x"})


class MarkEpisodeTest(unittest.TestCase):
    def setUp(self):
        api.answers.clear()
        api.marked.clear()
        api.searches.clear()
        kodi.show_ids.clear()
        self.player = player.RefractPlayer()

    def test_list_addon_giving_the_episode_its_show_id_marks_that_show(self):
        # 2026-12-04: The Testaments S1E1 played from a Trakt list, its uniqueid the show's TMDB id.
        api.answers[("tmdb", "287527", "episode", None, None, None)] = [
            found("xfiles", "The X-Files", 7, 19, {"tmdb": 4087})]
        api.answers[("tmdb", "287527", "episode", 1, 1, "tmdb")] = [
            found("testaments", "The Testaments", 1, 1, {"tmdb": 287527})]
        item = playing({"tmdb": "287527"}, 1, 1, showtitle="The Testaments")
        self.assertTrue(item.trackable())
        self.assertTrue(self.player._mark_episode(item))
        self.assertEqual(api.marked, [("testaments", 1, 1)])

    def test_list_addon_with_the_episode_own_id_marks_it(self):
        api.answers[("tmdb", "1982925", "episode", None, None, None)] = [found("severance", "Severance", 1, 1)]
        self.assertTrue(self.player._mark_episode(playing({"tmdb": "1982925"}, 1, 1, showtitle="Severance")))
        self.assertEqual(api.marked, [("severance", 1, 1)])

    def test_outside_the_library_a_show_with_another_title_is_never_marked(self):
        api.answers[("tmdb", "287620", "episode", None, None, None)] = [found("cagney", "Cagney & Lacey", 3, 4)]
        api.answers[("tmdb", "287620", "episode", 1, 1, "tmdb")] = [found("other", "Another Show", 1, 1)]
        self.assertFalse(self.player._mark_episode(
            playing({"tmdb": "287620"}, 1, 1, showtitle="Stuart Fails to Save the Universe")))
        self.assertEqual(api.marked, [])

    def test_outside_the_library_without_a_show_title_only_a_matching_episode_is_marked(self):
        api.answers[("tmdb", "287527", "episode", None, None, None)] = [found("xfiles", "The X-Files", 7, 19)]
        api.answers[("tmdb", "287527", "episode", 1, 1, "tmdb")] = [found("testaments", "The Testaments", 1, 1)]
        self.assertFalse(self.player._mark_episode(playing({"tmdb": "287527"}, 1, 1)))
        self.assertEqual(api.marked, [])

    def test_library_episode_carrying_its_show_id_goes_to_the_show(self):
        # 2026-11-29: The Gilded Age S4E1, its uniqueid the show's TMDB id 81723 (Bergerac S4E5 as an episode).
        api.answers[("tmdb", "81723", "episode", 4, 1, "tmdb")] = [found("gilded", "The Gilded Age", 4, 1)]
        item = playing({"tmdb": "81723"}, 4, 1, showtitle="The Gilded Age", tvshowid=7, show_uniqueid={"tmdb": "81723"})
        self.assertTrue(self.player._mark_episode(item))
        self.assertEqual(api.marked, [("gilded", 4, 1)])
        self.assertNotIn(("tmdb", "81723", "episode", None, None, None), api.searches)

    def test_library_episode_found_on_another_show_is_skipped(self):
        api.answers[("tvdb", "555", "episode", None, None, None)] = [found("other", "Other", 2, 2, {"tvdb": 9})]
        api.answers[("tvdb", "100", "episode", 2, 2, "tvdb")] = [found("mine", "Mine", 2, 2, {"tvdb": 100})]
        item = playing({"tvdb": "555"}, 2, 2, showtitle="Mine", tvshowid=3, show_uniqueid={"tvdb": "100"})
        self.assertTrue(self.player._mark_episode(item))
        self.assertEqual(api.marked, [("mine", 2, 2)])

    def test_library_keeps_its_own_numbering_for_an_episode_found_by_id(self):
        # A TheTVDB-scraped library can number an episode differently from TMDB: the show's ids decide.
        api.answers[("tvdb", "555", "episode", None, None, None)] = [found("mine", "Mine", 1, 13, {"tvdb": 100})]
        item = playing({"tvdb": "555"}, 2, 1, showtitle="Mine", tvshowid=3, show_uniqueid={"tvdb": "100"})
        self.assertTrue(self.player._mark_episode(item))
        self.assertEqual(api.marked, [("mine", 1, 13)])

    def test_an_episode_without_numbers_is_not_tracked(self):
        self.assertFalse(playing({"tmdb": "1"}, -1, -1, showtitle="Show").trackable())


class TitleTest(unittest.TestCase):
    def test_titles_compare_without_case_accents_punctuation_article_or_year(self):
        self.assertTrue(player._same_title("The Office (2005)", {"title": "Office"}))
        self.assertTrue(player._same_title("Pokémon: Horizons", {"title": "x", "original_title": "pokemon horizons"}))
        self.assertFalse(player._same_title("Cagney & Lacey", {"title": "The X-Files"}))
        self.assertFalse(player._same_title("", {"title": ""}))


if __name__ == "__main__":
    unittest.main()
