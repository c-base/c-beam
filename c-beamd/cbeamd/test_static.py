"""
static files in production: the proxy at the station has no /static/
location, so the app has to serve its collected files itself (whitenoise).
"""

import tempfile
from contextlib import closing
from struct import unpack

import pytest
from django.core.management import call_command
from django.template.loader import render_to_string
from django.test import Client, override_settings


# the 404 for a missing file falls through to django, whose error page renders
# the assistant's context processor, which looks the user up in the session
@pytest.mark.django_db
def test_collected_static_files_are_served_with_debug_off():
    with tempfile.TemporaryDirectory() as root:
        with override_settings(STATIC_ROOT=root, DEBUG=False):
            call_command('collectstatic', interactive=False, verbosity=0)
            client = Client()   # a fresh middleware stack, scanning the new STATIC_ROOT
            response = client.get('/static/assistant.js')
            assert response.status_code == 200
            assert b'cbeamAssistant' in b''.join(response.streaming_content)
            response.close()   # whitenoise streams the file; unclosed, it is a ResourceWarning
            response = client.get('/static/assistant.css')
            assert response.status_code == 200
            assert response['Content-Type'].startswith('text/css')
            response.close()
            for size in (144, 114, 72, 57):
                url = f'/static/c-beam-touch-icon-{size}-precomposed.png'
                with closing(client.get(url)) as icon:
                    assert icon.status_code == 200
                    assert icon['Content-Type'] == 'image/png'
                    # The PNG's IHDR dimensions must match the advertised sizes.
                    assert unpack('>II', b''.join(icon.streaming_content)[16:24]) == (size, size)
            assert client.get('/static/does-not-exist.js').status_code == 404


@pytest.mark.parametrize('template', ['base.django', 'dash_base_b3.django'])
@override_settings(STATIC_URL='/assets/')
def test_touch_icons_use_static_urls(template):
    html = render_to_string('cbeamd/' + template)
    for size in (144, 114, 72, 57):
        href = f'/assets/c-beam-touch-icon-{size}-precomposed.png'
        assert f'rel="apple-touch-icon" sizes="{size}x{size}" href="{href}"' in html
