
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('collector', '0002_rename_collector_co_data_ty_8b5a8e_idx_collector_c_data_ty_55c98e_idx_and_more'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='AssetRelation',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('relation_type', models.CharField(choices=[('resolves_to', '解析到'), ('contains', '包含')], max_length=32)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.CreateModel(
            name='Asset',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('kind', models.CharField(choices=[('website', '站点/域名'), ('ip', 'IP'), ('network', '网段')], max_length=16)),
                ('key', models.CharField(max_length=255)),
                ('display', models.CharField(blank=True, default='', max_length=255)),
                ('last_url', models.CharField(blank=True, default='', max_length=500)),
                ('last_ip', models.CharField(blank=True, default='', max_length=64)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'indexes': [models.Index(fields=['kind', 'key'], name='collector_a_kind_2bca37_idx'), models.Index(fields=['key'], name='collector_a_key_4280c1_idx'), models.Index(fields=['updated_at'], name='collector_a_updated_531df8_idx')],
                'constraints': [models.UniqueConstraint(fields=('kind', 'key'), name='collector_asset_kind_key_uniq')],
            },
        ),
        migrations.AddField(
            model_name='collecteddata',
            name='asset',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='collected_data', to='collector.asset'),
        ),
        migrations.AddIndex(
            model_name='collecteddata',
            index=models.Index(fields=['asset', 'created_at'], name='collector_c_asset_i_a388f0_idx'),
        ),
        migrations.AddField(
            model_name='assetrelation',
            name='from_asset',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='relations_from', to='collector.asset'),
        ),
        migrations.AddField(
            model_name='assetrelation',
            name='to_asset',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='relations_to', to='collector.asset'),
        ),
        migrations.AddIndex(
            model_name='assetrelation',
            index=models.Index(fields=['relation_type', 'created_at'], name='collector_a_relatio_9a2705_idx'),
        ),
        migrations.AddIndex(
            model_name='assetrelation',
            index=models.Index(fields=['from_asset', 'relation_type'], name='collector_a_from_as_0e052a_idx'),
        ),
        migrations.AddIndex(
            model_name='assetrelation',
            index=models.Index(fields=['to_asset', 'relation_type'], name='collector_a_to_asse_851393_idx'),
        ),
        migrations.AddConstraint(
            model_name='assetrelation',
            constraint=models.UniqueConstraint(fields=('relation_type', 'from_asset', 'to_asset'), name='collector_asset_rel_uniq'),
        ),
    ]
