from django.test import TestCase, Client
from django.urls import reverse
from unittest.mock import patch
import os

from core import views

# File path used by the app
RECENT_SEARCHES_FILE = "recent_searches.txt"

class BasicStepOutTests(TestCase):
    def setUp(self):
        self.client = Client()
        # Ensure the recent searches file is clean
        if os.path.exists(RECENT_SEARCHES_FILE):
            os.remove(RECENT_SEARCHES_FILE)

    def tearDown(self):
        # Clean up after tests
        if os.path.exists(RECENT_SEARCHES_FILE):
            os.remove(RECENT_SEARCHES_FILE)

    def test_home_page_loads(self):
        """Home page loads successfully."""
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "StepOut")

    @patch('core.views.requests.get')
    def test_weather_search_by_city(self, mock_get):
        """Weather search returns data in context when searching by city."""
        mock_get.return_value.json.return_value = {
            "location": {"name": "Sydney", "lat": -33.87, "lon": 151.21, "tz_id": "Australia/Sydney"},
            "current": {"temp_c": 25, "condition": {"text": "Sunny", "icon": "icon_url"}}
        }

        response = self.client.post(reverse('home'), data={'city': 'Sydney', 'category': 'cafe'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('weather_data', response.context)
        self.assertEqual(response.context['weather_data']['city'], "Sydney")
        self.assertIn("Sunny", response.context['suggestion'])

    @patch('core.views.requests.get')
    def test_weather_search_by_location(self, mock_get):
        """Weather search returns data in context when using latitude and longitude."""
        mock_get.return_value.json.return_value = {
            "location": {"name": "Coimbatore", "lat": 11.01, "lon": 76.96, "tz_id": "Asia/Kolkata"},
            "current": {"temp_c": 28, "condition": {"text": "Cloudy", "icon": "icon_url"}}
        }

        response = self.client.post(reverse('home'), data={
            'lat': 11.01,
            'lon': 76.96,
            'category': 'park'
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('weather_data', response.context)
        self.assertEqual(response.context['weather_data']['city'], "Coimbatore")
        self.assertIn("cloudy", response.context['suggestion'].lower())

    def test_save_and_load_recent_searches(self):
        """Recent searches save and load correctly."""
        views.save_search("Coimbatore")
        views.save_search("Sydney")
        searches = views.load_recent_searches()
        self.assertEqual(searches[0], "Sydney")
        self.assertEqual(searches[1], "Coimbatore")

    def test_recent_searches_max_limit(self):
        """Ensure that only the 10 most recent searches are kept."""
        # Add 12 searches
        for i in range(12):
            views.save_search(f"City{i}")

        searches = views.load_recent_searches()
        # Should only keep last 10 searches
        self.assertEqual(len(searches), 10)
        self.assertEqual(searches[0], "City11")  # Most recent
        self.assertEqual(searches[-1], "City2")  # Oldest kept
