import unittest
from xml.etree import ElementTree

from arcade import arcade
from update_profile import current_streak, generate, top_languages


def day(count):
    return dict(date="2026-05-20", weekday=3, contributionCount=count,
                contributionLevel="FIRST_QUARTILE" if count else "NONE")


class ProfileTests(unittest.TestCase):
    def test_streak(self):
        for counts, expected in [([2, 2, 3], 3), ([1, 2, 0], 2), ([3, 0, 0], 0), ([0, 2], 1)]:
            self.assertEqual(current_streak([day(n) for n in counts]), expected)

    def test_language_totals_exclude_forks(self):
        def repo(name, size, fork=False):
            lang = dict(name=name, color="#aaa")
            return dict(isFork=fork, languages=dict(edges=[dict(node=lang, size=size)]))

        languages = top_languages([repo("Dart", 1), repo("Dart", 2), repo("Go", 1),
                                   repo("Python", 200, True)])
        self.assertEqual(languages, [("Dart", "#aaa", 75), ("Go", "#aaa", 25)])

    def test_refresh(self):
        calendar = dict(totalContributions=0, weeks=[dict(contributionDays=[day(0)])])
        user = dict(login="rizalzaky23", name="A & B", createdAt="2024-01-01",
                    followers=dict(totalCount=9), contributionsCollection=dict(
                        totalCommitContributions=0, contributionCalendar=calendar))
        repo = dict(stargazerCount=2, forkCount=3, isFork=False, languages=dict(edges=[]),
                    description="one <two> & three", primaryLanguage=None)
        repos = {"spotbot": repo}

        cards = generate(user, repos, "avatar")
        self.assertEqual(len(cards), 10)
        self.assertEqual(cards, generate(user, repos, "avatar"))
        self.assertNotIn('<use href="#volley"', cards["contribution-arcade-v3"])
        self.assertIn("A &amp; B", cards["card-animated"])
        self.assertIn("one &lt;two&gt; &amp; three", cards["card-02-spotbot"])

        calendar.update(totalContributions=7, weeks=[dict(contributionDays=[day(7)])])
        user["followers"]["totalCount"] = 24
        user["contributionsCollection"]["totalCommitContributions"] = 5
        cards = generate(user, repos, "avatar")
        for card in ("stats-panel", "profile-signal"):
            for value in (7, 5, 24):
                self.assertIn(f">{value}<", cards[card])
        self.assertIn("24 followers", cards["collector-banner"])
        self.assertIn("20 May • 7 contributions", cards["contribution-arcade-v3"])
        for element in ElementTree.fromstring(cards["contribution-arcade-v3"]).iter():
            if "keyTimes" in element.attrib:
                times = list(map(float, element.get("keyTimes").split(";")))
                self.assertEqual(times, sorted(set(times)))
                self.assertEqual((times[0], times[-1]), (0, 1))
                self.assertEqual(len(times), len(element.get("values").split(";")))

        calendar["totalContributions"] = 8
        with self.assertRaises(ValueError):
            generate(user, repos, "avatar")

    def test_arcade_bursts(self):
        weeks = [dict(contributionDays=[day(1)]) for _ in range(53)]
        shots = ElementTree.fromstring("<g>" + arcade(weeks)["shots"] + "</g>")
        launches = [float(beam.find("animate").get("keyTimes").split(";")[1])
                    for beam in shots.iter("use")]
        self.assertEqual(len(launches), 39)
        self.assertEqual(len(list(shots.iter("text"))), 3)
        self.assertTrue(all(0 < b - a < .08 for a, b in zip(launches, launches[1:])))
