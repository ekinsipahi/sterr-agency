from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('growth', '0015_shared_usernames'),
    ]

    operations = [
        migrations.AddField(
            model_name='agencysubscription',
            name='last_day_for',
            field=models.DateTimeField(blank=True, help_text='"Yarın yenileniyor" e-postası bu dönem bitişi için gönderildi',
                                       null=True, verbose_name='Son gün e-postası gönderilen dönem'),
        ),
    ]
