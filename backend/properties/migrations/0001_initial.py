# Generated manually for initial setup.
from django.db import migrations, models
import django.core.validators
from decimal import Decimal


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Property",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=180)),
                ("description", models.TextField(blank=True)),
                ("city", models.CharField(db_index=True, max_length=100)),
                ("district", models.CharField(db_index=True, max_length=100)),
                ("address", models.CharField(max_length=220)),
                (
                    "latitude",
                    models.DecimalField(
                        decimal_places=6,
                        max_digits=9,
                        validators=[
                            django.core.validators.MinValueValidator(Decimal("-90.0")),
                            django.core.validators.MaxValueValidator(Decimal("90.0")),
                        ],
                    ),
                ),
                (
                    "longitude",
                    models.DecimalField(
                        decimal_places=6,
                        max_digits=9,
                        validators=[
                            django.core.validators.MinValueValidator(Decimal("-180.0")),
                            django.core.validators.MaxValueValidator(Decimal("180.0")),
                        ],
                    ),
                ),
                (
                    "property_type",
                    models.CharField(
                        choices=[("apartment", "Apartment"), ("house", "House"), ("villa", "Villa")],
                        db_index=True,
                        default="apartment",
                        max_length=20,
                    ),
                ),
                ("rooms", models.PositiveSmallIntegerField(db_index=True, validators=[django.core.validators.MinValueValidator(1)])),
                ("area_sqm", models.DecimalField(decimal_places=2, max_digits=8, validators=[django.core.validators.MinValueValidator(1)])),
                ("price_eur", models.DecimalField(decimal_places=2, max_digits=12, validators=[django.core.validators.MinValueValidator(1)])),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "ordering": ["-updated_at", "-id"],
                "indexes": [
                    models.Index(fields=["city", "district"], name="properties_p_city_0ec8f7_idx"),
                    models.Index(fields=["property_type", "rooms"], name="properties_p_propert_1bc3cc_idx"),
                ],
            },
        ),
    ]

