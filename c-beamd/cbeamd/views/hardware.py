"""
Hardware and artefacts

Split out of the original views.py; function bodies are unchanged.
"""

import time
from datetime import timedelta
from threading import Timer
from urllib.parse import urljoin, urlsplit

import cbeamdcfg as cfg
import requests
from django.shortcuts import render
from django.utils import timezone
from ..json_rpc_client import jsonrpc_method

from ..models import Mission
from ..tools.artefactguide import parse_index

from . import helpers
from .activity import activitylog
from .audio import sounds
from .bar import get_barstatus
from .events import event_list
from .web import stats_list, user_list


@jsonrpc_method('smile', authenticated=True)
def smile(request):
    return "aye"


# @jsonrpc_method('hwstorage(Boolean)', authenticated=True, validate=True)
@jsonrpc_method('hwstorage')
def hwstorage(request):
    global timer
    # global hwstorage_state
    # if hwstorage_state == "open":
    # return
    # hwstorage_state = "open"

    def close():
        # hwstorage_state = "closed"
        pass
    timer = Timer(30.0, close)
    timer.start()
    return "aye"


def hwstorage_web(request):
    result = hwstorage(request, True)
    return render(request, 'cbeamd/c_buttons.django', {'result': 'Software-Endlager wurde geöffnet: %s' % result})


# the index is paginated; this is a guard against a next-link that loops
ARTEFACT_MAX_PAGES = 20
# all pages together must not take longer than this many seconds
ARTEFACT_FETCH_BUDGET = 8


@jsonrpc_method('artefact_list')
def artefact_list(request):
    """
    returns a list of available artefacts
    """
    # read from the artefact guide, as
    #   {'name': url name, 'slug': '/artefact/<name>', 'title': ..., 'url': ...}
    # name and slug are what the old guide's index gave and clients build
    # links from; title (the display name) and url (absolute) are newer.
    # fetched at most every ARTEFACT_CACHE_SECONDS; when the guide cannot be
    # reached the last list is served, see helpers.RemoteFetch.
    stamp = helpers.artefactcache_time
    if stamp and timezone.now() - stamp < timedelta(seconds=helpers.ARTEFACT_CACHE_SECONDS):
        return helpers.artefactcache
    if cfg.artefact_json_url or cfg.artefact_list_url:
        helpers.artefact_fetch.attempt(_fetch_artefacts)
    return helpers.artefactcache


def _artefact(path, title, page_url):
    """the list entry for the artefact at `path` (absolute or relative to page_url)."""
    link = urljoin(page_url, path)
    slug = urlsplit(link).path.rstrip('/')
    name = slug.rsplit('/', 1)[-1]
    return {'name': name, 'slug': slug, 'title': title or name, 'url': link}


def _fetch_artefacts():
    deadline = time.monotonic() + ARTEFACT_FETCH_BUDGET
    artefacts = None
    if cfg.artefact_json_url:
        artefacts = _artefacts_from_json(cfg.artefact_json_url)
    if artefacts is None and cfg.artefact_list_url:
        artefacts = _artefacts_from_index(cfg.artefact_list_url, deadline)
    if not artefacts:
        raise ValueError("no artefacts found at %s" % (cfg.artefact_json_url or cfg.artefact_list_url))
    helpers.artefactcache = artefacts
    helpers.artefactcache_time = timezone.now()


def _artefacts_from_json(url):
    """
    the guide's /artefacts.json: {"artefacts": [{"slug", "title", "path", ...}]}.
    none when the url does not serve that document — a guide without the file
    answers the path with its html start page and a 200 — so that the caller
    can fall back to the html index. a guide that is down raises.
    """
    response = requests.get(url, timeout=helpers.FETCH_TIMEOUT)
    response.raise_for_status()
    try:
        entries = response.json()['artefacts']
        return [_artefact(entry['path'], entry.get('title'), url) for entry in entries]
    except (ValueError, KeyError, TypeError):
        return None


def _artefacts_from_index(index_url, deadline):
    """the artefacts on the cards of the guide's paginated html index."""
    # all pages or nothing: a list cut short by a failing page would pass
    # for the complete one for an hour
    artefacts = []
    seen = set()
    url = index_url
    for _ in range(ARTEFACT_MAX_PAGES):
        if time.monotonic() > deadline:
            raise TimeoutError("the artefact index took longer than %ss" % ARTEFACT_FETCH_BUDGET)
        response = requests.get(url, timeout=helpers.FETCH_TIMEOUT)
        response.raise_for_status()
        # the guide sends no charset and requests would then guess latin-1
        response.encoding = 'utf-8'
        entries, next_page = parse_index(response.text)
        for title, href in entries:
            artefact = _artefact(href, title, url)
            if artefact['url'] not in seen:
                seen.add(artefact['url'])
                artefacts.append(artefact)
        if not next_page:
            break
        url = urljoin(url, next_page)
    return artefacts


@jsonrpc_method('artefact_base_url')
def get_artefact_base_url(request):
    """
    returns the base URL for artefacts
    """
    return [helpers.artefact_base_url]


def artefact_list_web(request):
    return render(request, 'cbeamd/artefact_list.django', {'artefact_list': artefact_list(request)})


@jsonrpc_method('app_data')
def app_data(request):
    """
    returns a large data structure that contains all current status information that is required by the c-beam app
    """
    missions = [mission.dic() for mission in Mission.objects.order_by('-status', 'short_description')]
    return {'user': user_list(request), 'events': event_list(request), 'artefacts': artefact_list(request), 'missions': missions, 'activitylog': activitylog(request), 'stats': stats_list(request), 'barstatus': get_barstatus(request), 'sounds': sounds(request)}
