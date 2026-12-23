from django.db import migrations, models


class Migration(migrations.Migration):
    """Only the list of allowed names grows; the database itself does not change."""

    dependencies = [
        ("crawl", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="crawlhit",
            name="site",
            field=models.CharField(
                "Site", max_length=12,
                choices=[("sterragency", "sterragency.com"), ("ipsterr", "ipsterr.com"), ("proxysterr", "proxysterr.com"), ("maskaproxy", "maskaproxy.com")],
            ),
        ),
    ]
