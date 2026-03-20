from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Property(models.Model):
    class PropertyType(models.TextChoices):
        APARTMENT = "apartment", "Apartment"
        HOUSE = "house", "House"
        VILLA = "villa", "Villa"

    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    city = models.CharField(max_length=100, db_index=True)
    district = models.CharField(max_length=100, db_index=True)
    address = models.CharField(max_length=220)
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[MinValueValidator(Decimal("-90.0")), MaxValueValidator(Decimal("90.0"))],
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[MinValueValidator(Decimal("-180.0")), MaxValueValidator(Decimal("180.0"))],
    )
    property_type = models.CharField(
        max_length=20, choices=PropertyType.choices, default=PropertyType.APARTMENT, db_index=True
    )
    rooms = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)], db_index=True)
    area_sqm = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(1)])
    price_eur = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(1)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-id"]
        indexes = [
            models.Index(fields=["city", "district"]),
            models.Index(fields=["property_type", "rooms"]),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.city}/{self.district})"

