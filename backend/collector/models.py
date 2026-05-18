from django.conf import settings
from django.db import models


class Asset(models.Model):
    KIND_WEBSITE = 'website'
    KIND_IP = 'ip'
    KIND_NETWORK = 'network'

    KIND_CHOICES = [
        (KIND_WEBSITE, '站点/域名'),
        (KIND_IP, 'IP'),
        (KIND_NETWORK, '网段'),
    ]

    kind = models.CharField(max_length=16, choices=KIND_CHOICES)
    key = models.CharField(max_length=255)
    display = models.CharField(max_length=255, blank=True, default='')
    last_url = models.CharField(max_length=500, blank=True, default='')
    last_ip = models.CharField(max_length=64, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['kind', 'key'], name='collector_asset_kind_key_uniq'),
        ]
        indexes = [
            models.Index(fields=['kind', 'key']),
            models.Index(fields=['key']),
            models.Index(fields=['updated_at']),
        ]


class AssetRelation(models.Model):
    TYPE_RESOLVES_TO = 'resolves_to'
    TYPE_CONTAINS = 'contains'

    TYPE_CHOICES = [
        (TYPE_RESOLVES_TO, '解析到'),
        (TYPE_CONTAINS, '包含'),
    ]

    relation_type = models.CharField(max_length=32, choices=TYPE_CHOICES)
    from_asset = models.ForeignKey(
        Asset,
        on_delete=models.CASCADE,
        related_name='relations_from',
    )
    to_asset = models.ForeignKey(
        Asset,
        on_delete=models.CASCADE,
        related_name='relations_to',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['relation_type', 'from_asset', 'to_asset'], name='collector_asset_rel_uniq'),
        ]
        indexes = [
            models.Index(fields=['relation_type', 'created_at']),
            models.Index(fields=['from_asset', 'relation_type']),
            models.Index(fields=['to_asset', 'relation_type']),
        ]


class CollectedData(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'

    STATUS_CHOICES = [
        (STATUS_PENDING, '待审核'),
        (STATUS_APPROVED, '已通过'),
        (STATUS_REJECTED, '已拒绝'),
    ]

    data_type = models.CharField(max_length=32)
    target = models.CharField(max_length=255, blank=True, default='')
    asset = models.ForeignKey(
        Asset,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='collected_data',
    )
    summary = models.CharField(max_length=500, blank=True, default='')
    payload = models.JSONField(default=dict)
    is_private = models.BooleanField(default=False)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='collected_data_created',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='collected_data_reviewed',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_note = models.TextField(blank=True, default='')

    class Meta:
        indexes = [
            models.Index(fields=['data_type', 'status', 'created_at']),
            models.Index(fields=['target']),
            models.Index(fields=['asset', 'created_at']),
            models.Index(fields=['created_by', 'created_at']),
        ]


class DataAccessLog(models.Model):
    action = models.CharField(max_length=64)
    data_id = models.BigIntegerField(null=True, blank=True)
    data_type = models.CharField(max_length=32, blank=True, default='')
    ip = models.CharField(max_length=64, blank=True, default='')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='data_access_logs',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['action', 'created_at']),
            models.Index(fields=['data_type', 'created_at']),
            models.Index(fields=['data_id', 'created_at']),
            models.Index(fields=['user', 'created_at']),
        ]


class NucleiTemplate(models.Model):
    template_id = models.CharField(max_length=255, unique=True)
    name = models.CharField(max_length=255, blank=True, default='')
    severity = models.CharField(max_length=32, blank=True, default='')
    description = models.TextField(blank=True, default='')
    path = models.CharField(max_length=500, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['severity']),
            models.Index(fields=['template_id']),
        ]
