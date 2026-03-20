from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Property


class PropertyApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.superuser = user_model.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="adminpass123",
        )
        cls.regular_user = user_model.objects.create_user(
            username="viewer",
            email="viewer@example.com",
            password="viewerpass123",
        )

        Property.objects.create(
            title="Berlin Mitte Apartment",
            city="Berlin",
            district="Mitte",
            address="Street 1",
            latitude=52.5201,
            longitude=13.4051,
            property_type=Property.PropertyType.APARTMENT,
            rooms=2,
            area_sqm=60,
            price_eur=360000,
        )
        Property.objects.create(
            title="Berlin Mitte Premium Apartment",
            city="Berlin",
            district="Mitte",
            address="Street 3",
            latitude=52.5210,
            longitude=13.4040,
            property_type=Property.PropertyType.APARTMENT,
            rooms=4,
            area_sqm=100,
            price_eur=800000,
        )
        Property.objects.create(
            title="Berlin Neukolln Apartment",
            city="Berlin",
            district="Neukolln",
            address="Street 2",
            latitude=52.4900,
            longitude=13.4300,
            property_type=Property.PropertyType.APARTMENT,
            rooms=3,
            area_sqm=80,
            price_eur=400000,
        )

    def test_property_list_filter_by_district(self):
        response = self.client.get(reverse("property-list"), {"district": "Neukolln"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["district"], "Neukolln")

    def test_statistics_returns_total(self):
        response = self.client.get(reverse("property-statistics"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["total_properties"], 3)

    def test_valuation_estimate(self):
        payload = {
            "city": "Berlin",
            "district": "Mitte",
            "area_sqm": "70.00",
            "property_type": "apartment",
        }
        response = self.client.post(reverse("property-valuation"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["benchmark_source"], "district")
        self.assertGreater(Decimal(response.data["estimated_price"]), Decimal("0"))

    def test_purchase_opportunities_returns_underpriced_properties(self):
        response = self.client.get(reverse("property-opportunities"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data["count"], 1)
        first_item = response.data["results"][0]
        self.assertEqual(first_item["district"], "Mitte")
        self.assertGreater(
            Decimal(first_item["estimated_price"]),
            Decimal(first_item["price_eur"]),
        )

    def test_superuser_login_success(self):
        payload = {"username": "admin", "password": "adminpass123"}
        response = self.client.post(reverse("superuser-login"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("token", response.data)

    def test_regular_user_cannot_login_to_superuser_entry(self):
        payload = {"username": "viewer", "password": "viewerpass123"}
        response = self.client.post(reverse("superuser-login"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_superuser_can_create_property(self):
        login_response = self.client.post(
            reverse("superuser-login"),
            {"username": "admin", "password": "adminpass123"},
            format="json",
        )
        token = login_response.data["token"]

        payload = {
            "title": "New Entry Test Flat",
            "description": "Created from superuser entry screen.",
            "city": "Berlin",
            "district": "Mitte",
            "address": "Admin Street 11",
            "latitude": "52.515101",
            "longitude": "13.403201",
            "property_type": "apartment",
            "rooms": 3,
            "area_sqm": "83.50",
            "price_eur": "512000.00",
        }
        response = self.client.post(
            reverse("superuser-property-create"),
            payload,
            format="json",
            HTTP_AUTHORIZATION=f"Token {token}",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["title"], "New Entry Test Flat")

    def test_property_create_requires_token(self):
        payload = {
            "title": "Unauthorized Entry",
            "description": "",
            "city": "Berlin",
            "district": "Mitte",
            "address": "No Auth Street",
            "latitude": "52.515101",
            "longitude": "13.403201",
            "property_type": "apartment",
            "rooms": 2,
            "area_sqm": "60.00",
            "price_eur": "300000.00",
        }
        response = self.client.post(
            reverse("superuser-property-create"),
            payload,
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
