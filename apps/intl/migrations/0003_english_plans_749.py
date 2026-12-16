"""English (USD) plans now start at $749 (Spark $749, Momentum $1,499, Dominance $2,499): user decision,
2026-12-16. The seeded market row held 1000."""
from django.db import migrations


def lower(apps, schema_editor):
    apps.get_model("intl", "Market").objects.filter(pk="en").update(usd_price=749)


def restore(apps, schema_editor):
    apps.get_model("intl", "Market").objects.filter(pk="en").update(usd_price=1000)


class Migration(migrations.Migration):
    dependencies = [("intl", "0002_seed_markets")]
    operations = [migrations.RunPython(lower, restore)]
