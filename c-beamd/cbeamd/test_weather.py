from unittest.mock import patch

import pytest
from django.urls import reverse


@pytest.mark.django_db
@pytest.mark.parametrize('solar_image', [False, True])
def test_weather_shows_radar_with_optional_station_image(client, solar_image):
    with patch('cbeamd.views.display.staticfiles_storage.exists', return_value=solar_image):
        response = client.get(reverse('weather'))

    assert response.status_code == 200
    html = response.content.decode()
    assert 'src="https://embed.windy.com/embed.html?' in html
    assert 'overlay=radar' in html
    assert 'wetteronline.de' not in html
    assert ('solar_img.jpg' in html) == solar_image
