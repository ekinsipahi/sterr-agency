"""Take the linksterr.com case study off the site (user decision, 2026-12-01): the promotion pages
speak of "our own network", and the site no longer names the network's brand. Unpublished, not
deleted: it can be switched back on in the admin."""
from django.db import migrations

SLUG = "linksterr-saas-3000-kullanici"


def unpublish(apps, schema_editor):
    apps.get_model("works", "CaseStudy").objects.filter(slug=SLUG).update(is_published=False, is_featured=False)


def publish(apps, schema_editor):
    apps.get_model("works", "CaseStudy").objects.filter(slug=SLUG).update(is_published=True)


class Migration(migrations.Migration):
    dependencies = [("works", "0007_rename_seo_slug")]
    operations = [migrations.RunPython(unpublish, publish)]
