from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='CollectedData',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('data_type', models.CharField(max_length=32)),
                ('target', models.CharField(blank=True, default='', max_length=255)),
                ('summary', models.CharField(blank=True, default='', max_length=500)),
                ('payload', models.JSONField(default=dict)),
                ('is_private', models.BooleanField(default=False)),
                ('status', models.CharField(choices=[('pending', '待审核'), ('approved', '已通过'), ('rejected', '已拒绝')], default='pending', max_length=16)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('reviewed_at', models.DateTimeField(blank=True, null=True)),
                ('review_note', models.TextField(blank=True, default='')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='collected_data_created', to=settings.AUTH_USER_MODEL)),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='collected_data_reviewed', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'indexes': [
                    models.Index(fields=['data_type', 'status', 'created_at'], name='collector_co_data_ty_8b5a8e_idx'),
                    models.Index(fields=['target'], name='collector_co_target_3ce55a_idx'),
                    models.Index(fields=['created_by', 'created_at'], name='collector_co_created_7fbbcf_idx'),
                ],
            },
        ),
        migrations.CreateModel(
            name='DataAccessLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('action', models.CharField(max_length=64)),
                ('data_id', models.BigIntegerField(blank=True, null=True)),
                ('data_type', models.CharField(blank=True, default='', max_length=32)),
                ('ip', models.CharField(blank=True, default='', max_length=64)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='data_access_logs', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'indexes': [
                    models.Index(fields=['action', 'created_at'], name='collector_da_action_0f7da0_idx'),
                    models.Index(fields=['data_type', 'created_at'], name='collector_da_data_ty_617df0_idx'),
                    models.Index(fields=['data_id', 'created_at'], name='collector_da_data_id_49d71a_idx'),
                    models.Index(fields=['user', 'created_at'], name='collector_da_user_i_5e9eb6_idx'),
                ],
            },
        ),
    ]

