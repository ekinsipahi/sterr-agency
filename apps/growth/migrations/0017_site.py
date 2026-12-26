from django.db import migrations, models


def site():
    return models.CharField(db_default="sterragency.com", default="sterragency.com", editable=False, max_length=40, verbose_name="Site")


class Migration(migrations.Migration):
    """Which site a package, an account and a sign-in came from. The default stays in the database: rows written by the
    version that is still running while this goes out are ours."""

    dependencies = [
        ("growth", "0016_last_day_for"),
    ]

    operations = [
        migrations.AddField(model_name="agencysubscription", name="site", field=site()),
        migrations.AddField(model_name="customer", name="site", field=site()),
        migrations.AddField(model_name="accountactivity", name="site", field=site()),
    ]
