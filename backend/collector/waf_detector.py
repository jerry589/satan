import logging
import requests
import json
import os
import time
from typing import Dict
try:
    from wafw00f.main import WAFW00F
    HAS_WAFW00F = True
except ImportError:
    HAS_WAFW00F = False

logger = logging.getLogger(__name__)

class WAFDetector:
    def __init__(self):
        self.signatures = self._load_signatures()

    def _load_signatures(self):
        try:
            sig_path = os.path.join(os.path.dirname(__file__), 'waf_signatures.json')
            if os.path.exists(sig_path):
                with open(sig_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"加载 WAF 指纹库失败: {e}")
        return {}

    def detect(self, target: str, timeout: int = 30) -> Dict:
        if not target.startswith(('http://', 'https://')):
            target = f'http://{target}'
            
        result = {
            'target': target,
            'waf_detected': False,
            'detected_wafs': [],
            'headers': {},
            'server': '',
            'status_code': None,
            'content_type': '',
            'timestamp': time.time() * 1000,
            'scan_time': '0s'
        }
        
        start_time = time.time()
        try:
            requests.packages.urllib3.disable_warnings()
            resp = requests.get(target, timeout=timeout, verify=False, allow_redirects=True)
            result.update({
                'status_code': resp.status_code,
                'headers': dict(resp.headers),
                'server': resp.headers.get('Server', 'Unknown'),
                'content_type': resp.headers.get('Content-Type', 'Unknown')
            })
            
            # 2. 本地指纹库匹配
            for name, sig in self.signatures.items():
                reasons = []
                for h in sig.get('headers', []):
                    if any(h.lower() in k.lower() for k in resp.headers.keys()):
                        reasons.append(f"Header 匹配: {h}")
                if resp.text:
                    for c in sig.get('content', []):
                        if c.lower() in resp.text.lower():
                            reasons.append(f"内容匹配: {c}")
                if 'status_codes' in sig and resp.status_code in sig['status_codes']:
                    pass 

                if reasons:
                    result['waf_detected'] = True
                    result['detected_wafs'].append({'name': name, 'confidence': 80, 'reasons': reasons})
            if HAS_WAFW00F:
                try:
                    attacker = WAFW00F(target)
                    wafs = attacker.identwaf(list_all=False)
                    if wafs:
                        result['waf_detected'] = True
                        for waf in wafs:
                            if not any(w['name'] == str(waf) for w in result['detected_wafs']):
                                result['detected_wafs'].append({
                                    'name': str(waf), 
                                    'confidence': 95, 
                                    'reasons': [f"wafw00f 引擎识别成功"]
                                })
                except Exception as w_e:
                    logger.warning(f"wafw00f scan error: {w_e}")

        except Exception as e:
            logger.error(f"WAF 检测出错: {e}")
            result['error'] = str(e)
            
        result['scan_time'] = f"{time.time() - start_time:.2f}s"
        # 兼容性别名
        result['wafs'] = result['detected_wafs']
        return result
