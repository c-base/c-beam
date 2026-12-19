"""The issues RPC should return the full list, even beyond GitHub's first page."""

from unittest.mock import Mock, call, patch

import pytest
import requests
from django.core.cache import cache


@pytest.fixture
def github():
    cache.delete('cbeamd:meta:open-issues')
    with patch('cbeamd.views.display.requests.get') as get:
        yield get
    cache.delete('cbeamd:meta:open-issues')


def rpc_issues(client):
    return client.post(
        '/rpc/', {'jsonrpc': '2.0', 'method': 'issues', 'id': 1},
        content_type='application/json',
    ).json()


@pytest.mark.django_db
def test_issues_follows_pagination_and_excludes_pull_requests(client, github):
    url = 'https://api.github.com/repos/c-base/meta/issues'
    first = Mock(links={'next': {'url': url + '?page=2'}})
    first.json.return_value = [{'number': 3}, {'number': 2, 'pull_request': {}}]
    last = Mock(links={})
    last.json.return_value = [{'number': 1}]
    github.side_effect = [first, last]

    expected = [{'number': 3}, {'number': 1}]
    assert rpc_issues(client)['result'] == expected
    assert rpc_issues(client)['result'] == expected
    assert github.call_args_list == [
        call(url, params={'state': 'open', 'per_page': 100, 'page': page}, timeout=5)
        for page in (1, 2)
    ]


@pytest.mark.django_db
def test_failed_page_does_not_cache_partial_results(client, github):
    first = Mock(links={'next': {}})
    first.json.return_value = [{'number': 3}]
    failure = Mock()
    failure.raise_for_status.side_effect = requests.HTTPError('rate limited')
    retry = Mock(links={})
    retry.json.return_value = []
    github.side_effect = [first, failure, retry]

    assert rpc_issues(client)['error']['code'] == -32603
    assert rpc_issues(client)['result'] == []
