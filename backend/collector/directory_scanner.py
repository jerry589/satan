import threading
import requests
import json
import time
import os
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor
import logging

logger = logging.getLogger(__name__)

class DirectoryScanner:
    def __init__(self, target, timeout=10, threads=10, tech_stack=None, callback=None):
        self.target = target if target.endswith('/') else target + '/'
        self.timeout = timeout
        self.max_threads = threads
        self.tech_stack = tech_stack
        self.callback = callback
        self.results = []
        self.stop_event = threading.Event()
        self.wordlist = self._load_wordlist()
        self.progress = 0
        self.total = len(self.wordlist)
        self.processed = 0

    def _load_wordlist(self):
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            json_path = os.path.join(base_dir, 'directory_wordlists.json')
            
            with open(json_path, 'r', encoding='utf-8') as f:
                wordlists = json.load(f)
            paths = set(wordlists.get('common', []))
            if self.tech_stack:
                if self.tech_stack in wordlists:
                    paths.update(wordlists[self.tech_stack])
                elif self.tech_stack == 'common':
                    pass
                else:
                    pass
            
            return sorted(list(paths))
        except Exception as e:
            logger.error(f"Failed to load wordlists: {e}")
            return ['admin', 'login', 'robots.txt']

    def scan(self):
        with ThreadPoolExecutor(max_workers=self.max_threads) as executor:
            for path in self.wordlist:
                if self.stop_event.is_set():
                    break
                executor.submit(self._check_path, path)
        
        return {
            'target': self.target,
            'results': {
                'all': self.results,
                'accessible': [r for r in self.results if r['accessible']],
                'found': [r for r in self.results if r['exists']]
            },
            'stats': {
                'total': self.total,
                'scanned': self.processed,
                'found': len([r for r in self.results if r['exists']])
            }
        }

    def _check_path(self, path):
        if self.stop_event.is_set():
            return

        url = urljoin(self.target, path)
        result = {
            'path': path,
            'url': url,
            'status_code': 0,
            'content_length': 0,
            'content_type': '',
            'exists': False,
            'accessible': False
        }

        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            resp = requests.get(url, headers=headers, timeout=self.timeout, allow_redirects=True, stream=True)
            
            result['status_code'] = resp.status_code
            result['content_type'] = resp.headers.get('Content-Type', '')
            if 'Content-Length' in resp.headers:
                result['content_length'] = int(resp.headers['Content-Length'])
            else:
                content = resp.content
                result['content_length'] = len(content)
            
            if 200 <= resp.status_code < 300:
                result['exists'] = True
                result['accessible'] = True
            elif resp.status_code in [301, 302, 307, 308]:
                result['exists'] = True
            elif resp.status_code in [401, 403]:
                result['exists'] = True
            
            
        except Exception as e:

            pass
        finally:
            self.processed += 1
            if self.callback:
                self.callback(self.processed, self.total)
            

            if result['status_code'] != 404 and result['status_code'] != 0:
                self.results.append(result)

    def stop(self):
        self.stop_event.set()
