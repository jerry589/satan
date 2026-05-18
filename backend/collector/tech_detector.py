import logging
from typing import Dict
try:
    import wappalyzer
    from wappalyzer import Wappalyzer, WebPage
    HAS_WAPPALYZER = True
except ImportError:
    HAS_WAPPALYZER = False
    
logger = logging.getLogger(__name__)

class TechDetector:
    """技术栈检测器 - 基于 python-Wappalyzer 引擎"""
    
    def detect(self, target: str, scan_type: str = 'balanced', timeout: int = 30) -> Dict:
        """
        检测目标的技术栈信息
        
        Args:
            target: 目标 URL 或域名
            scan_type: 扫描深度 ('fast', 'balanced', 'full') - 注：python-wappalyzer 主要基于 WebPage 分析
            timeout: 网络请求超时时间
            
        Returns:
            dict: 包含 technologies 和 categories 的结果，兼容前端 normalizeToGroups 逻辑
        """
        if not target.startswith(('http://', 'https://')):
            target = f'http://{target}'
            
        logger.info(f"开始技术栈检测: {target}, 模式: {scan_type}")
        
        result = {
            'target': target,
            'technologies': [],
            'categories': [],
            'status': 'success',
            'timestamp': None
        }
        
        if not HAS_WAPPALYZER:
            logger.error("Wappalyzer 库未安装")
            result['status'] = 'error'
            result['message'] = "Wappalyzer library not installed"
            return result
        
        try:
            wappalyzer_instance = Wappalyzer.latest()
            
            # 获取网页内容
            # 这里直接使用标准用法
            webpage = WebPage.new_from_url(target, timeout=timeout)
            
            # 执行分析
            detections = wappalyzer_instance.analyze_with_versions_and_categories(webpage)
            
            if not detections:
                logger.warning(f"Wappalyzer 未能在目标中识别出任何技术: {target}")
                return result
                
            categories_set = set()
            technologies = []
            for tech_name, info in detections.items():
                tech_categories = info.get('categories', [])
                
                # 收集所有分类
                for cat in tech_categories:
                    categories_set.add(cat)
                
                # 获取版本号 (取第一个)
                versions = info.get('versions', [])
                version = versions[0] if versions else ''
                if not version and tech_name.lower() in ['nginx', 'apache', 'iis']:
                    server_header = webpage.headers.get('server', '')
                    if tech_name.lower() in server_header.lower():
                        parts = server_header.split('/')
                        if len(parts) > 1 and parts[0].lower() == tech_name.lower():
                            version = parts[1].split(' ')[0] # 处理可能的后缀
                if not version and tech_name == 'PHP':
                    powered_by = webpage.headers.get('x-powered-by', '')
                    if 'PHP/' in powered_by:
                        version = powered_by.split('PHP/')[1].split(' ')[0]

                technologies.append({
                    'name': tech_name,
                    'version': version,
                    'confidence': 100,
                    'categories': tech_categories
                })
            self._detect_backend_heuristics(webpage, technologies, categories_set)
            
            result['technologies'] = technologies
            result['categories'] = [{'id': cat, 'name': cat} for cat in categories_set]
            
            import time
            result['timestamp'] = time.time() * 1000
            
            logger.info(f"技术栈检测完成: 发现 {len(technologies)} 项技术")
            
        except Exception as e:
            logger.error(f"技术栈检测执行出错: {e}", exc_info=True)
            result['status'] = 'error'
            result['message'] = str(e)
            
        return result

    def _detect_backend_heuristics(self, webpage, technologies, categories_set):
        """基于 HTTP 特征补充检测"""
        headers = {k.lower(): v for k, v in webpage.headers.items()}
        cookies = headers.get('set-cookie', '')
        heuristics = [
            {
                'name': 'Django',
                'categories': ['Web frameworks'],
                'check': lambda: 'csrftoken' in cookies
            },
            {
                'name': 'Laravel',
                'categories': ['Web frameworks'],
                'check': lambda: 'laravel_session' in cookies or 'XSRF-TOKEN' in cookies
            },
            {
                'name': 'Spring',
                'categories': ['Web frameworks'],
                'check': lambda: 'JSESSIONID' in cookies
            },
            {
                'name': 'Java',
                'categories': ['Programming languages'],
                'check': lambda: 'JSESSIONID' in cookies or 'jsp' in webpage.url
            },
            {
                'name': 'ASP.NET',
                'categories': ['Web frameworks'],
                'check': lambda: 'asp.net_sessionid' in cookies.lower() or 'x-aspnet-version' in headers
            },
            {
                'name': 'Node.js',
                'categories': ['Programming languages'],
                'check': lambda: 'connect.sid' in cookies
            },
             {
                'name': 'Express',
                'categories': ['Web frameworks'],
                'check': lambda: 'connect.sid' in cookies and 'x-powered-by' in headers and 'express' in headers['x-powered-by'].lower()
            },
             {
                'name': 'Python',
                'categories': ['Programming languages'],
                'check': lambda: 'csrftoken' in cookies or ('server' in headers and 'python' in headers['server'].lower())
            },
             {
                'name': 'PHP',
                'categories': ['Programming languages'],
                'check': lambda: 'PHPSESSID' in cookies or ('x-powered-by' in headers and 'php' in headers['x-powered-by'].lower())
            }
        ]
        
        existing_names = {t['name'] for t in technologies}
        
        for rule in heuristics:
            if rule['name'] not in existing_names:
                if rule['check']():
                    technologies.append({
                        'name': rule['name'],
                        'version': '',
                        'confidence': 80,
                        'categories': rule['categories']
                    })
                    for cat in rule['categories']:
                        categories_set.add(cat)

