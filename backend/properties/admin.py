from django.contrib import admin

from .models import Property


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "city",
        "district",
        "property_type",
        "rooms",
        "area_sqm",
        "price_eur",
    )
    list_filter = ("city", "district", "property_type", "rooms")
    search_fields = ("title", "address", "district", "city")

