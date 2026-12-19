"""The retained user/who payload is a snapshot, not a boarding event."""

import json
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone

from cbeamd.views import auth, helpers, seteta


@pytest.mark.django_db
def test_retained_presence_tracks_boarding_and_leaving(rf, monkeypatch):
    request = rf.post('/rpc/')
    user = helpers.getuser('crew')
    user.no_google = True
    user.save()
    monkeypatch.setattr(helpers, 'newarrivallist', {})
    monkeypatch.setattr(helpers, 'newetalist', {})
    monkeypatch.setattr(helpers.cfg, 'mqtt_enabled', True)

    with (
        patch.object(auth, 'monitord'),
        patch.object(auth, 'welcometts'),
        patch.object(helpers.mqtt_publish, 'single') as send,
    ):
        def snapshot(*events):
            assert [call.args[0] for call in send.call_args_list] == [*events, 'user/who']
            assert send.call_args.kwargs['retain'] is True
            data = json.loads(send.call_args.args[1])
            send.reset_mock()
            return data

        seteta(request, 'crew', '1845')
        assert snapshot('user/eta')['eta'] == {'crew': '1845'}

        auth.force_login(request, 'crew')
        boarded = snapshot('user/boarding')
        assert boarded['available'] == ['crew']
        assert boarded['eta'] == {}

        auth.force_logout(request, 'crew')
        assert snapshot('user/leaving')['available'] == []

        auth.stealth_login(request, 'crew')
        assert snapshot()['available'] == ['crew']
        user.refresh_from_db()
        user.logintime -= timedelta(seconds=helpers.hysterese + 1)
        user.save()
        auth.stealth_logout(request, 'crew')
        assert snapshot()['available'] == []

        seteta(request, 'crew', '1845')
        assert snapshot('user/eta')['eta'] == {'crew': '1845'}
        seteta(request, 'crew', '0')
        assert snapshot()['eta'] == {}
