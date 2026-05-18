
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('collector', '0004_nucleitemplate'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='nucleitemplate',
            name='author',
        ),
        migrations.RemoveField(
            model_name='nucleitemplate',
            name='content',
        ),
        migrations.RemoveField(
            model_name='nucleitemplate',
            name='updated_at',
        ),
        migrations.AddField(
            model_name='nucleitemplate',
            name='path',
            field=models.CharField(blank=True, default='', max_length=500),
        ),
        migrations.AlterField(
            model_name='nucleitemplate',
            name='name',
            field=models.CharField(blank=True, default='', max_length=255),
        ),
        migrations.AlterField(
            model_name='nucleitemplate',
            name='severity',
            field=models.CharField(blank=True, default='', max_length=32),
        ),
        migrations.AddIndex(
            model_name='nucleitemplate',
            index=models.Index(fields=['severity'], name='collector_n_severit_7d191a_idx'),
        ),
        migrations.AddIndex(
            model_name='nucleitemplate',
            index=models.Index(fields=['template_id'], name='collector_n_templat_3dc9b5_idx'),
        ),
    ]
