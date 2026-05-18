from django.apps import AppConfig


class CollectorConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'collector'

    def ready(self):
        from django.db.models.signals import post_migrate

        def _ensure_default_accounts(sender, **kwargs):
            try:
                from django.contrib.auth import get_user_model
                from django.contrib.auth.models import Group

                User = get_user_model()

                collector_group, _ = Group.objects.get_or_create(name='collector')
                analyst_group, _ = Group.objects.get_or_create(name='analyst')

                user = User.objects.filter(username__iexact='user').first()
                if not user:
                    user = User.objects.create_user(username='user', password='123456')

                if not user.is_staff:
                    user.is_staff = True
                    user.save(update_fields=['is_staff'])

                if not user.groups.filter(name='collector').exists():
                    user.groups.add(collector_group)
                if not user.groups.filter(name='analyst').exists():
                    user.groups.add(analyst_group)
            except Exception:
                return

        post_migrate.connect(_ensure_default_accounts, sender=self, weak=False, dispatch_uid='collector.ensure_default_accounts')
