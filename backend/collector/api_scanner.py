import requests
import re
import json
import logging
from urllib.parse import urljoin, urlparse

logger = logging.getLogger(__name__)

class ApiScanner:
    def __init__(self, target_url, auth_config=None, proxies=None, custom_endpoints=None):
        self.target_url = target_url.rstrip('/')
        self.auth_config = auth_config or {}
        self.proxies = proxies
        self.session = requests.Session()
        self.endpoints = set(custom_endpoints) if custom_endpoints else set()
        self.vulnerabilities = []
        self.common_paths = [
            '/api', '/api/v1', '/api/v2', '/v1', '/v2', 
            '/swagger/v1/swagger.json', '/swagger.json', '/openapi.json',
            '/actuator', '/health', '/metrics', '/env',
            '/user', '/admin', '/login', '/auth'
        ]
        self.sensitive_patterns = {
            'email': r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
            'phone': r'\b1[3-9]\d{9}\b',
            'id_card': r'\b\d{15}|\d{18}\b',
            'api_key': r'(?i)(api_key|apikey|secret|token)["\']?\s*[:=]\s*["\']?([a-zA-Z0-9]{16,})["\']?',
            'password': r'(?i)(password|passwd|pwd)["\']?\s*[:=]\s*["\']?([^"\']+)["\']?'
        }

    def _get_headers(self, role='none'):
        headers = {
            'User-Agent': 'Satan-ApiScanner/1.0',
            'Content-Type': 'application/json'
        }
        if role == 'admin' and self.auth_config.get('admin_token'):
            headers['Authorization'] = self.auth_config['admin_token']
        elif role == 'user' and self.auth_config.get('user_token'):
            headers['Authorization'] = self.auth_config['user_token']
        elif role == 'test_user' and self.auth_config.get('test_user_token'):
            headers['Authorization'] = self.auth_config['test_user_token']
        return headers

    def validate_auth(self):
        """
        Validate the provided authentication tokens against a known protected endpoint.
        Returns a dict with status of each token.
        """
        results = {}
        test_endpoints = [
            '/api/auth/me', '/api/user/me', '/api/v1/me', '/api/users/me', 
            '/auth/me', '/user/profile', '/api/admin/users'
        ]
        if self.auth_config.get('validate_endpoint'):
            test_endpoints.insert(0, self.auth_config.get('validate_endpoint'))

        for role, token_key in [('admin', 'admin_token'), ('user', 'user_token'), ('test_user', 'test_user_token')]:
            token = self.auth_config.get(token_key)
            if not token:
                results[role] = {'status': 'missing', 'valid': False, 'details': 'Token not provided'}
                continue
            is_valid = False
            endpoint_used = None
            status_code = None
            for ep in test_endpoints:
                try:
                    url = urljoin(self.target_url, ep)
                    resp = self.session.get(url, headers=self._get_headers(role), timeout=5, proxies=self.proxies)
                    status_code = resp.status_code
                    if resp.status_code in [200, 403]:
                        is_valid = True
                        endpoint_used = ep
                        break
                    elif resp.status_code == 401:
                        is_valid = False
                        endpoint_used = ep
                        break
                except Exception as e:
                    logger.debug(f"Auth validation error for {ep}: {e}")
            
            results[role] = {
                'status': 'valid' if is_valid else 'invalid',
                'valid': is_valid,
                'endpoint_used': endpoint_used,
                'last_status_code': status_code
            }
            
        return results

    def discover(self):
        """Discover API endpoints via common paths and swagger"""
        logger.info(f"Starting discovery on {self.target_url}")
        swagger_urls = [
            '/swagger/v1/swagger.json', 
            '/swagger.json', 
            '/v2/api-docs',
            '/api-docs',
            '/openapi.json'
        ]
        
        for path in swagger_urls:
            try:
                url = urljoin(self.target_url, path)
                resp = self.session.get(url, timeout=5, proxies=self.proxies)
                if resp.status_code == 200:
                    try:
                        spec = resp.json()
                        if 'paths' in spec:
                            for p in spec['paths']:
                                clean_path = re.sub(r'\{[^}]+\}', '1', p)
                                self.endpoints.add(clean_path)
                            logger.info(f"Discovered {len(self.endpoints)} endpoints from Swagger at {path}")
                    except:
                        pass
            except Exception as e:
                logger.debug(f"Failed to fetch swagger at {path}: {e}")
        for path in self.common_paths:
            try:
                url = urljoin(self.target_url, path)
                resp = self.session.get(url, timeout=3, proxies=self.proxies)
                if resp.status_code in [200, 401, 403]:
                    self.endpoints.add(path)
            except:
                pass
                
        return list(self.endpoints)

    def scan_endpoint(self, endpoint):
        """Scan a single endpoint for vulnerabilities"""
        full_url = urljoin(self.target_url, endpoint)
        vulns = []
        try:
            resp = self.session.get(full_url, headers=self._get_headers('none'), timeout=5, proxies=self.proxies)
            if resp.status_code == 200:
                if 'application/json' in resp.headers.get('Content-Type', ''):
                    is_public = any(p in endpoint.lower() for p in ['login', 'public', 'health', 'version', 'swagger', 'docs'])
                    if not is_public:
                        vulns.append({
                            'type': 'unauthorized_access',
                            'severity': 'high',
                            'endpoint': endpoint,
                            'description': f'Endpoint accessible without authentication. Status: {resp.status_code}',
                            'recommendation': 'Implement authentication (e.g., JWT, OAuth) and ensure all sensitive endpoints require valid credentials.'
                        })
                self._check_sensitive_info(endpoint, resp.text, vulns)
            self._check_security_headers(endpoint, resp.headers, vulns)
            try:
                opts_resp = self.session.options(full_url, timeout=5, proxies=self.proxies)
                allow_header = opts_resp.headers.get('Allow', '')
                unsafe_methods = ['TRACE', 'TRACK', 'DEBUG']
                found_unsafe = [m for m in unsafe_methods if m in allow_header.upper()]
                if found_unsafe:
                    vulns.append({
                        'type': 'unsafe_http_methods',
                        'severity': 'medium',
                        'endpoint': endpoint,
                        'description': f'Unsafe HTTP methods enabled: {", ".join(found_unsafe)}',
                        'recommendation': 'Disable unsafe HTTP methods like TRACE, TRACK, DEBUG on the web server.'
                    })
            except:
                pass
            
        except Exception as e:
            logger.debug(f"Error scanning {endpoint} (Unauth): {e}")
        if 'admin' in endpoint and self.auth_config.get('user_token'):
            try:
                resp = self.session.get(full_url, headers=self._get_headers('user'), timeout=5, proxies=self.proxies)
                if resp.status_code == 200:
                    vulns.append({
                        'type': 'vertical_privilege_escalation',
                        'severity': 'critical',
                        'endpoint': endpoint,
                        'description': 'Admin endpoint accessible with User token',
                        'recommendation': 'Enforce role-based access control (RBAC). Verify user roles on the server side for every privileged action.'
                    })
            except Exception as e:
                logger.debug(f"Error scanning {endpoint} (Vertical): {e}")
        if self.auth_config.get('user_token') and self.auth_config.get('test_user_token'):
            id_match = re.search(r'/(\d+)', endpoint)
            if id_match:
                resource_id = id_match.group(1)
                try:
                    resp = self.session.get(full_url, headers=self._get_headers('test_user'), timeout=5, proxies=self.proxies)
                    if resp.status_code == 200:
                         vulns.append({
                            'type': 'horizontal_privilege_escalation',
                            'severity': 'high',
                            'endpoint': endpoint,
                            'description': f'Potential IDOR: Resource {resource_id} accessible by another user',
                            'recommendation': 'Implement object-level permission checks. Ensure the user requesting the resource is the owner.'
                        })
                except Exception as e:
                    logger.debug(f"Error scanning {endpoint} (Horizontal): {e}")

        return vulns

    def _check_sensitive_info(self, endpoint, text, vulns):
        for name, pattern in self.sensitive_patterns.items():
            try:
                matches = re.findall(pattern, text)
                if matches:
                    sample = str(matches[:3])
                    vulns.append({
                        'type': 'sensitive_info_exposure',
                        'severity': 'medium',
                        'endpoint': endpoint,
                        'description': f'Potential {name} leak in response',
                        'evidence': sample
                    })
            except:
                pass

    def _check_security_headers(self, endpoint, headers, vulns):
        missing_headers = []
        headers_lower = {k.lower(): v for k, v in headers.items()}
        
        if 'strict-transport-security' not in headers_lower:
            missing_headers.append('HSTS')
        if 'content-security-policy' not in headers_lower:
            missing_headers.append('CSP')
        if 'x-content-type-options' not in headers_lower:
            missing_headers.append('X-Content-Type-Options')
            
        if missing_headers:
            vulns.append({
                'type': 'security_headers_missing',
                'severity': 'low',
                'endpoint': endpoint,
                'description': f'Missing security headers: {", ".join(missing_headers)}'
            })
        acao = headers_lower.get('access-control-allow-origin')
        if acao == '*':
            vulns.append({
                'type': 'cors_misconfiguration',
                'severity': 'medium',
                'endpoint': endpoint,
                'description': 'CORS allows all origins (*)',
                'recommendation': 'Restrict Access-Control-Allow-Origin to trusted domains only. Avoid using wildcard (*).'
            })

    def run(self):
        self.discover()
        all_vulns = []
        for ep in self.endpoints:
            v = self.scan_endpoint(ep)
            if v:
                all_vulns.extend(v)
        self.vulnerabilities = all_vulns
        return {
            'endpoints_count': len(self.endpoints),
            'vulnerabilities': all_vulns
        }
