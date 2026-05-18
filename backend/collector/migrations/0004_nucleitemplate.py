
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('collector', '0003_assetrelation_asset_collecteddata_asset_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='NucleiTemplate',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=255)),
                ('template_id', models.CharField(max_length=255, unique=True)),
                ('content', models.TextField()),
                ('description', models.TextField(blank=True, default='')),
                ('severity', models.CharField(choices=[('info', 'Info'), ('low', 'Low'), ('medium', 'Medium'), ('high', 'High'), ('critical', 'Critical')], default='info', max_length=16)),
                ('author', models.CharField(blank=True, default='', max_length=255)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
        ),
    ]
