import unittest

from scripts import repository_catalog as catalog


def repository(name, **overrides):
    data = {
        "name": name,
        "owner": {"login": catalog.OWNER},
        "visibility": "public",
        "private": False,
        "archived": False,
        "fork": False,
        "description": "A project",
        "language": "Python",
        "pushed_at": "2026-12-01T10:00:00Z",
        "topics": [],
    }
    data.update(overrides)
    return data


class CatalogTests(unittest.TestCase):
    def test_only_public_owned_repositories(self):
        repos = [
            repository("gillex"),
            repository("private-example", private=True, visibility="private"),
            repository("internal-example", visibility="internal"),
            repository("different-owner", owner={"login": "someone-else"}),
            repository(catalog.OWNER),
        ]
        self.assertEqual([r["name"] for r in catalog.public_repositories(repos)], ["gillex"])
        output = catalog.render(repos)
        self.assertIn("1 public repositories indexed", output)
        self.assertNotIn("private-example", output)
        self.assertNotIn("internal-example", output)
        self.assertNotIn("different-owner", output)

    def test_selected_organizations_and_export(self):
        repos = [
            repository("personal-tool", topics=["prototype"]),
            repository("public-plugin", owner={"login": "ojs-inator"}),
            repository("private-plugin", owner={"login": "ojs-inator"}, private=True, visibility="private"),
            repository(".github", owner={"login": "ojs-inator"}),
            repository("unselected", owner={"login": "someone-else"}),
        ]
        data = catalog.catalog_data(repos)
        self.assertFalse(data["preview"])
        self.assertEqual(len(data["repositories"]), 2)
        by_name = {r["name"]: r for r in data["repositories"]}
        self.assertEqual(by_name["personal-tool"]["maturity"], "Prototype")
        self.assertEqual(by_name["public-plugin"]["category"], "Publishing & infrastructure")
        self.assertEqual(by_name["public-plugin"]["url"], "https://github.com/ojs-inator/public-plugin")
        self.assertNotIn("private-plugin", catalog.render(repos))

    def test_category_precedence(self):
        self.assertEqual(catalog.category(repository("gillex", topics=["gamedev"])),
                         "NLP & computational linguistics")
        self.assertEqual(catalog.category(repository("new-tool", topics=["language-learning"])),
                         "Language learning")
        self.assertEqual(catalog.category(repository("unknown")), catalog.OTHER)
        self.assertEqual(catalog.category(repository("gillex", fork=True)), catalog.FORKS)
        self.assertEqual(catalog.category(repository("gillex", archived=True)), catalog.ARCHIVED)

    def test_render_order_and_escaping(self):
        older = repository("old-tool", topics=["nlp"], pushed_at="2025-01-01T00:00:00Z")
        newer = repository("new-tool", topics=["nlp"], description="<tag> | [x](bad)")
        output = catalog.render([older, newer])
        self.assertLess(output.index("[new-tool]"), output.index("[old-tool]"))
        self.assertIn("&lt;tag&gt; &#124; &#91;x&#93;(bad)", output)
        self.assertEqual(output, catalog.render([newer, older]))


if __name__ == "__main__":
    unittest.main()
