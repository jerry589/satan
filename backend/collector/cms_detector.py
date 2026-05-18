"""
CMS检测引擎 - 基于指纹库识别CMS类型和版本
"""
import json
import os
import re
import hashlib
import logging
from typing import Dict, List, Tuple
import requests
from urllib.parse import urljoin, urlparse
try:
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
except:
    pass
 
logger = logging.getLogger(__name__)


class CMSDetector:
    """CMS检测器 - 支持多种指纹识别方法"""
    
    def __init__(self):
        self.signatures = {}
        self.cmsprint_db = []
        self._load_signatures()
    
    def _load_signatures(self):
        """加载CMS指纹库"""
        try:
            sig_path = os.path.join(os.path.dirname(__file__), 'cms_signatures.json')
            if os.path.exists(sig_path):
                with open(sig_path, 'r', encoding='utf-8') as f:
                    self.signatures = json.load(f)
                logger.info(f"加载了 {len(self.signatures)} 个CMS签名")
            cmsprint_path = os.path.join(os.path.dirname(__file__), 'cmsprint.json')
            if os.path.exists(cmsprint_path):
                with open(cmsprint_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.cmsprint_db = data.get('RECORDS', [])
                logger.info(f"加载了 {len(self.cmsprint_db)} 个CMS哈希指纹")
        except Exception as e:
            logger.error(f"加载CMS指纹库失败: {e}")
    
    def detect(self, target: str, timeout: int = 30) -> Dict:
        """
        检测目标的CMS类型
        
        Args:
            target: 目标URL
            timeout: 超时时间(秒)
        
        Returns:
            检测结果字典
        """
        logger.info(f"开始CMS检测: target={target}, timeout={timeout}")
        if not target.startswith(('http://', 'https://')):
            target = f'http://{target}'
        
        result = {
            'target': target,
            'url': target,
            'cms_detected': False,
            'detected_cms': [],
            'scan_time': '',
            'scan_duration': '0s',
            'high_confidence_count': 0,
            'total_cves': 0,
            'response_info': {
                'status_code': None,
                'server': 'Unknown',
                'content_type': 'Unknown',
                'content_length': 0
            }
        }
        
        import time
        start_time = time.time()
        
        try:
            logger.info(f"正在获取目标页面: {target}")
            # 获取目标页面
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(target, headers=headers, timeout=min(timeout, 15), verify=False, allow_redirects=True)
            
            logger.info(f"页面获取成功: status={response.status_code}, size={len(response.content)}")
            
            # 更新响应信息
            result['url'] = response.url
            result['response_info'] = {
                'status_code': response.status_code,
                'server': response.headers.get('Server', 'Unknown'),
                'content_type': response.headers.get('Content-Type', 'Unknown'),
                'content_length': len(response.content)
            }
            
            # 方法1: 使用结构化签名检测
            logger.info("开始结构化签名检测")
            try:
                structured_results = self._detect_by_signatures(target, response)
                logger.info(f"结构化签名检测完成，发现 {len(structured_results)} 个CMS")
            except Exception as e:
                logger.error(f"结构化签名检测失败: {e}", exc_info=True)
                structured_results = []
            
            # 方法2: 使用哈希指纹检测（仅在结构化检测未找到时使用）
            hash_results = []
            if len(structured_results) == 0:
                logger.info("开始哈希指纹检测")
                try:
                    hash_results = self._detect_by_hash(target, response, timeout)
                    logger.info(f"哈希指纹检测完成，发现 {len(hash_results)} 个CMS")
                except Exception as e:
                    logger.error(f"哈希指纹检测失败: {e}", exc_info=True)
                    hash_results = []
            else:
                logger.info("跳过哈希检测（已通过结构化签名找到CMS）")
            
            # 合并结果
            all_cms = {}
            
            # 添加结构化检测结果
            for cms in structured_results:
                cms_name = cms['name']
                if cms_name not in all_cms or cms['confidence'] > all_cms[cms_name]['confidence']:
                    all_cms[cms_name] = cms
            
            # 添加哈希检测结果
            for cms in hash_results:
                cms_name = cms['name']
                if cms_name not in all_cms:
                    all_cms[cms_name] = cms
                else:
                    # 合并证据
                    all_cms[cms_name]['evidence'].extend(cms['evidence'])
                    all_cms[cms_name]['confidence'] = min(100, all_cms[cms_name]['confidence'] + 10)
            
            # 转换为列表并排序
            result['detected_cms'] = sorted(all_cms.values(), key=lambda x: x['confidence'], reverse=True)
            result['cms_detected'] = len(result['detected_cms']) > 0
            result['high_confidence_count'] = sum(1 for cms in result['detected_cms'] if cms['confidence'] >= 70)
            result['total_cves'] = sum(len(cms.get('cves', [])) for cms in result['detected_cms'])
            
            logger.info(f"检测完成: cms_detected={result['cms_detected']}, count={len(result['detected_cms'])}")
            
        except requests.Timeout:
            error_msg = f'请求超时（超过{timeout}秒）'
            logger.warning(error_msg)
            result['error'] = error_msg
        except requests.ConnectionError as e:
            error_msg = f'连接失败: {str(e)}'
            logger.warning(error_msg)
            result['error'] = error_msg
        except Exception as e:
            error_msg = f'检测异常: {str(e)}'
            logger.error(error_msg, exc_info=True)
            result['error'] = error_msg
        
        # 计算耗时
        duration = time.time() - start_time
        result['scan_duration'] = f'{duration:.2f}s'
        
        from datetime import datetime
        result['scan_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        logger.info(f"CMS检测结束: 耗时={result['scan_duration']}")
        
        return result
    
    def _detect_by_signatures(self, target: str, response) -> List[Dict]:
        """使用结构化签名检测CMS"""
        detected = []
        
        for cms_name, sig in self.signatures.items():
            confidence = 0
            evidence = []
            version = None
            
            # 检查路径
            for path in sig.get('paths', []):
                try:
                    url = urljoin(target, path)
                    r = requests.head(url, timeout=5, verify=False, allow_redirects=False)
                    if r.status_code in [200, 301, 302, 403]:
                        confidence += sig.get('confidence_weights', {}).get('path', 20)
                        evidence.append(f'发现特征路径: {path}')
                        break
                except:
                    pass
            
            # 检查响应头
            for header, pattern in sig.get('headers', {}).items():
                header_value = response.headers.get(header, '')
                if pattern:
                    if re.search(pattern, header_value, re.I):
                        confidence += sig.get('confidence_weights', {}).get('header', 20)
                        evidence.append(f'响应头匹配: {header}')
                else:
                    if header_value:
                        confidence += sig.get('confidence_weights', {}).get('header', 20)
                        evidence.append(f'发现特征响应头: {header}')
            for meta_pattern in sig.get('meta_tags', []):
                if re.search(meta_pattern, response.text, re.I):
                    confidence += sig.get('confidence_weights', {}).get('meta', 15)
                    evidence.append(f'Meta标签匹配: {meta_pattern}')
                    
                    # 尝试提取版本
                    version_match = re.search(meta_pattern + r'[\\s\\/]+(\\d+\\.\\d+[.\\d]*)', response.text, re.I)
                    if version_match:
                        version = version_match.group(1)
            
            # 检查内容特征
            for content_pattern in sig.get('content_patterns', []):
                if re.search(content_pattern, response.text, re.I):
                    confidence += sig.get('confidence_weights', {}).get('content', 10)
                    evidence.append(f'内容特征匹配: {content_pattern}')
            
            # 如果有足够的置信度，添加到结果
            if confidence >= 30:  # 最低阈值
                detected.append({
                    'name': cms_name,
                    'version': version or '未知',
                    'category': sig.get('category', 'Unknown'),
                    'description': sig.get('description', ''),
                    'confidence': min(100, confidence),
                    'evidence': evidence,
                    'cves': []
                })
        
        return detected
    
    def _detect_by_hash(self, target: str, response, timeout: int) -> List[Dict]:
        """使用文件哈希检测CMS"""
        detected_cms = {}
        
        # 获取常见静态文件的哈希（大幅减少检查数量以提高速度）
        max_checks = 50  # 只检查前50个，避免超时
        checked = 0
        
        for record in self.cmsprint_db:
            if checked >= max_checks:
                break
                
            static_url = record.get('staticurl', '')
            if not static_url:
                continue
            
            try:
                url = urljoin(target, static_url)
                r = requests.get(url, timeout=3, verify=False)  # 减少超时时间
                checked += 1
                
                if r.status_code == 200:
                    md5_hash = hashlib.md5(r.content).hexdigest()
                    expected_hash = record.get('checksum', '')
                    
                    if md5_hash == expected_hash:
                        cms_name = record.get('cmsname', 'Unknown')
                        
                        if cms_name not in detected_cms:
                            detected_cms[cms_name] = {
                                'name': cms_name,
                                'version': '未知',
                                'category': record.get('type', 'Unknown'),
                                'description': record.get('remark', ''),
                                'confidence': 80,  # 哈希匹配置信度高
                                'evidence': [],
                                'cves': []
                            }
                        
                        detected_cms[cms_name]['evidence'].append(
                            f'文件哈希匹配: {static_url}'
                        )
                        detected_cms[cms_name]['confidence'] = min(100, detected_cms[cms_name]['confidence'] + 5)
            except:
                pass
        
        logger.info(f"哈希检测: 检查了 {checked} 个URL，发现 {len(detected_cms)} 个CMS")
        return list(detected_cms.values())
    
    def _calculate_md5(self, content: bytes) -> str:
        """计算内容的MD5哈希"""
        return hashlib.md5(content).hexdigest()
