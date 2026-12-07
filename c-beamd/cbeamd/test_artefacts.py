"""
Tests for the artefact list in views/hardware.py and its parser.

The list is read from the paginated index of the c-base artefact guide
(cbag3). The guide is never fetched here: the pages below are cut-down copies
of its markup, served through a patched requests.get.
"""

import threading
from datetime import timedelta
from unittest.mock import MagicMock, patch

import cbeamdcfg as cfg
from django.test import SimpleTestCase

from cbeamd.tools.artefactguide import parse_index
from cbeamd.views import helpers
from cbeamd.views.hardware import artefact_list

INDEX = "https://guide.test/artefact/"

# minified like the real thing: unquoted attributes, no closing </p>
PAGE_1 = """<!doctype html><html lang=c-lang><body><nav><a class=navbar-item href=/artefact/>artefacte</a></nav>
<div class="c-base-artifact-grid artifact-grid">
<div class="c-base-card card artifact-card" data-title="alien alarm" data-decc=unterdecc data-ring=com><a href=/artefact/alien-alarm/>
 <div class=card-image><img alt="alien alarm" src=/artefact/alien-alarm/50b18dd46e5fd.jpg></div><p class="title is-6">alien alarm</a></div>
<div class="c-base-card card artifact-card" data-decc=oberdecc data-title=c-tränke><a href=/artefact/c-traenke/><p class="title is-6">c-tränke</a></div>
</div>
<nav class=pagination><a class="pagination-next button" href=/artefact/page/2/>Next</a>
<ul><li><a class="pagination-link is-current">1</a><li><a class=pagination-link href=/artefact/page/2/>2</a></ul></nav>
<footer><a href=/pages/ui/>UI</a></footer>"""

PAGE_2 = """<div class="artifact-grid">
<div class="card artifact-card" data-title=matelight><a href=/artefact/matelight/><p>matelight</a></div>
</div>
<nav class=pagination><a class="pagination-previous button" href=/artefact/>Prev</a></nav>"""

PAGES = {INDEX: PAGE_1, "https://guide.test/artefact/page/2/": PAGE_2}

JSON = "https://guide.test/artefacts.json"

# name and slug are what the old guide's index gave: the url name, and the
# path without a trailing slash
ARTEFACTS = [
    {'name': 'alien-alarm', 'slug': '/artefact/alien-alarm', 'title': 'alien alarm',
     'url': 'https://guide.test/artefact/alien-alarm/'},
    {'name': 'c-traenke', 'slug': '/artefact/c-traenke', 'title': 'c-tränke',
     'url': 'https://guide.test/artefact/c-traenke/'},
    {'name': 'matelight', 'slug': '/artefact/matelight', 'title': 'matelight',
     'url': 'https://guide.test/artefact/matelight/'},
]

# what the guide's templates/artefacts.json renders, cut down
ARTEFACTS_JSON = {"artefacts": [
    {"slug": "alien-alarm", "title": "alien alarm", "path": "/artefact/alien-alarm/",
     "titles": {"clang": "alien alarm", "de": "alien alarm"}, "decc": ["unterdecc"], "image": None},
    {"slug": "c-traenke", "title": "c-tränke", "path": "/artefact/c-traenke/"},
    {"slug": "matelight", "title": "matelight", "path": "/artefact/matelight/"},
]}


def guide(pages=PAGES):
    """a requests.get that serves `pages`; an unknown url is an http error."""
    def get(url, **kwargs):
        response = MagicMock()
        # a guide without the json list answers that path with its start page
        response.json.side_effect = ValueError("not json")
        if url in pages and isinstance(pages[url], dict):
            response.json.side_effect = None
            response.json.return_value = pages[url]
        elif url in pages:
            response.text = pages[url]
        elif url == JSON:
            response.text = "<!doctype html><html><body>willcommen</body></html>"
        else:
            response.raise_for_status.side_effect = OSError("404 for %s" % url)
        return response
    return patch("cbeamd.views.hardware.requests.get", side_effect=get)


class ParseIndexTest(SimpleTestCase):
    def test_cards_and_next_page(self):
        artefacts, next_page = parse_index(PAGE_1)
        self.assertEqual(artefacts, [('alien alarm', '/artefact/alien-alarm/'), ('c-tränke', '/artefact/c-traenke/')])
        self.assertEqual(next_page, '/artefact/page/2/')

    def test_last_page_has_no_next(self):
        artefacts, next_page = parse_index(PAGE_2)
        self.assertEqual(artefacts, [('matelight', '/artefact/matelight/')])
        self.assertIsNone(next_page)

    def test_a_card_without_title_is_named_after_its_path(self):
        artefacts, _ = parse_index('<div class="artifact-card"><a href=/artefact/c-lab/>x</a></div>')
        self.assertEqual(artefacts, [('c-lab', '/artefact/c-lab/')])

    def test_parsers_do_not_share_state(self):
        parse_index(PAGE_1)
        self.assertEqual(len(parse_index(PAGE_2)[0]), 1)

    def test_a_page_without_cards(self):
        self.assertEqual(parse_index("<html><body><a href=/artefact/>artefacte</a></body></html>"), ([], None))


class ArtefactListTest(SimpleTestCase):
    def setUp(self):
        helpers.artefactcache, helpers.artefactcache_time = [], None
        helpers.artefact_fetch.reset()
        for name, value in (("artefact_list_url", INDEX), ("artefact_json_url", "")):
            patcher = patch.object(cfg, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(setattr, helpers, "artefactcache", [])
        self.addCleanup(setattr, helpers, "artefactcache_time", None)
        self.addCleanup(helpers.artefact_fetch.reset)

    def expire(self):
        helpers.artefactcache_time -= timedelta(seconds=helpers.ARTEFACT_CACHE_SECONDS + 1)

    def test_all_pages_are_read(self):
        with guide() as get:
            self.assertEqual(artefact_list(None), ARTEFACTS)
        self.assertEqual([call.args[0] for call in get.call_args_list], list(PAGES))
        for call in get.call_args_list:
            self.assertEqual(call.kwargs["timeout"], helpers.FETCH_TIMEOUT)

    def test_the_list_is_cached(self):
        with guide() as get:
            artefact_list(None)
            artefact_list(None)
        self.assertEqual(get.call_count, len(PAGES))

    def test_the_list_is_fetched_again_after_an_hour(self):
        with guide() as get:
            artefact_list(None)
            self.expire()
            artefact_list(None)
        self.assertEqual(get.call_count, 2 * len(PAGES))

    def test_a_stale_list_survives_an_outage(self):
        with guide():
            artefact_list(None)
        self.expire()
        with patch("cbeamd.views.hardware.requests.get", side_effect=OSError("timed out")):
            self.assertEqual(artefact_list(None), ARTEFACTS)

    def test_no_list_at_all_is_empty(self):
        with patch("cbeamd.views.hardware.requests.get", side_effect=OSError("timed out")):
            self.assertEqual(artefact_list(None), [])

    def test_a_failed_fetch_is_not_repeated_at_once(self):
        with patch("cbeamd.views.hardware.requests.get", side_effect=OSError("timed out")) as get:
            artefact_list(None)
            artefact_list(None)
        get.assert_called_once()

    def test_a_failing_page_fails_the_whole_fetch(self):
        with guide():
            artefact_list(None)
        self.expire()
        # page 2 is gone: the old, complete list is kept, not page 1 alone
        with guide({INDEX: PAGE_1.replace("alien alarm", "neu")}):
            self.assertEqual(artefact_list(None), ARTEFACTS)
        self.assertIsNotNone(helpers.artefact_fetch.retry_at)

    def test_a_page_without_artefacts_is_a_failure(self):
        with guide({INDEX: "<html><body>wartung</body></html>"}):
            self.assertEqual(artefact_list(None), [])
        self.assertIsNotNone(helpers.artefact_fetch.retry_at)

    def test_a_next_link_that_loops_ends(self):
        loop = PAGE_2 + '<a class=pagination-next href=/artefact/page/2/>Next</a>'
        with guide({INDEX: PAGE_1, "https://guide.test/artefact/page/2/": loop}) as get:
            self.assertEqual(artefact_list(None), ARTEFACTS)
        self.assertLessEqual(get.call_count, 20)

    def test_no_url_means_no_lookup(self):
        with patch.object(cfg, "artefact_list_url", ""), guide() as get:
            self.assertEqual(artefact_list(None), [])
        get.assert_not_called()


class ArtefactJsonTest(ArtefactListTest):
    """the same list from the guide's /artefacts.json, with the html index as fallback."""

    def setUp(self):
        super().setUp()
        patcher = patch.object(cfg, "artefact_json_url", JSON)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_the_json_list_is_one_request(self):
        with guide({JSON: ARTEFACTS_JSON}) as get:
            self.assertEqual(artefact_list(None), ARTEFACTS)
        get.assert_called_once()
        self.assertEqual(get.call_args.args[0], JSON)
        self.assertEqual(get.call_args.kwargs["timeout"], helpers.FETCH_TIMEOUT)

    def test_a_guide_without_json_falls_back_to_the_index(self):
        with guide() as get:
            self.assertEqual(artefact_list(None), ARTEFACTS)
        self.assertEqual([call.args[0] for call in get.call_args_list], [JSON] + list(PAGES))

    def test_json_of_another_shape_falls_back_to_the_index(self):
        with guide({**PAGES, JSON: {"items": []}}):
            self.assertEqual(artefact_list(None), ARTEFACTS)

    def test_json_alone_is_enough(self):
        with patch.object(cfg, "artefact_list_url", ""), guide({JSON: ARTEFACTS_JSON}):
            self.assertEqual(artefact_list(None), ARTEFACTS)

    def test_an_empty_json_list_is_a_failure(self):
        with patch.object(cfg, "artefact_list_url", ""), guide({JSON: {"artefacts": []}}):
            self.assertEqual(artefact_list(None), [])
        self.assertIsNotNone(helpers.artefact_fetch.retry_at)

    # the inherited tests count the requests for the html index alone
    def test_all_pages_are_read(self):
        pass

    def test_the_list_is_cached(self):
        with guide({JSON: ARTEFACTS_JSON}) as get:
            artefact_list(None)
            artefact_list(None)
        get.assert_called_once()

    def test_the_list_is_fetched_again_after_an_hour(self):
        with guide({JSON: ARTEFACTS_JSON}) as get:
            artefact_list(None)
            self.expire()
            artefact_list(None)
        self.assertEqual(get.call_count, 2)

    def test_a_next_link_that_loops_ends(self):
        pass

    def test_no_url_means_no_lookup(self):
        with patch.object(cfg, "artefact_json_url", ""), patch.object(cfg, "artefact_list_url", ""), guide() as get:
            self.assertEqual(artefact_list(None), [])
        get.assert_not_called()


class RemoteFetchTest(SimpleTestCase):
    """the guard that prices, artefacts and events share."""

    def setUp(self):
        self.fetch = helpers.RemoteFetch("the test list")

    def failing(self):
        raise OSError("no route to host")

    def test_success(self):
        calls = []
        self.assertTrue(self.fetch.attempt(lambda: calls.append(1)))
        self.assertEqual(calls, [1])
        self.assertIsNone(self.fetch.retry_at)

    def test_a_failure_is_swallowed_and_starts_the_pause(self):
        self.assertFalse(self.fetch.attempt(self.failing))
        calls = []
        self.assertFalse(self.fetch.attempt(lambda: calls.append(1)))
        self.assertEqual(calls, [])

    def test_the_pause_ends(self):
        self.fetch.attempt(self.failing)
        self.fetch.retry_at -= timedelta(seconds=helpers.FETCH_RETRY_SECONDS + 1)
        self.assertTrue(self.fetch.attempt(lambda: None))
        self.assertIsNone(self.fetch.retry_at)

    def test_the_lock_is_free_again_after_a_failure(self):
        self.fetch.attempt(self.failing)
        self.assertFalse(self.fetch.lock.locked())

    def test_a_second_thread_does_not_wait(self):
        started, finish = threading.Event(), threading.Event()

        def slow():
            started.set()
            finish.wait(5)

        first = threading.Thread(target=self.fetch.attempt, args=(slow,))
        first.start()
        self.addCleanup(first.join)
        self.addCleanup(finish.set)
        self.assertTrue(started.wait(5))
        calls = []
        self.assertFalse(self.fetch.attempt(lambda: calls.append(1)))
        self.assertEqual(calls, [])
        # having been turned away is not a failure: no pause
        self.assertIsNone(self.fetch.retry_at)
