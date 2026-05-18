import os
import yaml
import requests
import re
import os
import time
import urllib3
import hashlib
import base64
import json
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor, as_completed
from requests.adapters import HTTPAdapter

# 关闭 HTTPS 证书告警，避免扫描时输出大量无关警告。
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def debug_log(msg):
    try:
        with open('nuclei_debug.log', 'a', encoding='utf-8') as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except:
        pass

class NucleiEngine:
    def __init__(self, templates_path):
        self.templates_path = templates_path
        self.templates = []

    def _normalize_target(self, target):
        """
        Normalize target with protocol. 
        If protocol is missing, probe HTTPS then HTTP.
        """
        if target.startswith(('http://', 'https://')):
            return target
            
        # 先探测 HTTPS，可访问就优先使用 HTTPS。
        https_target = f"https://{target}"
        try:
            requests.head(https_target, timeout=3, verify=False, allow_redirects=True)
            return https_target
        except:
            pass
            
        # HTTPS 不通时回退到 HTTP，保证目标仍可被扫描。
        return f"http://{target}"
        
    def count_templates(self):
        """
        Quickly count YAML files in the directory without parsing.
        """
        count = 0
        if not os.path.isdir(self.templates_path):
            return 0
            
        for root, dirs, files in os.walk(self.templates_path):
            for file in files:
                if file.lower().endswith(('.yaml', '.yml')):
                    count += 1
        return count

    def load_templates(self, progress_callback=None):
        """
        Recursively load and parse all valid YAML templates from the directory.
        Returns the number of loaded templates.
        
        Args:
            progress_callback: Optional callback(current_count) to report loading progress
        """
        # 每次加载前先清空旧模板，避免重复累计。
        self.templates = []
        if not os.path.isdir(self.templates_path):
            debug_log(f"Template path not found: {self.templates_path}")
            return 0
        
        debug_log(f"Start loading templates from {self.templates_path}")
        start_time = time.time()
        
        # 递归遍历目录，筛选所有 yaml/yml 模板文件。
        
        count = 0
        for root, dirs, files in os.walk(self.templates_path):
            for file in files:
                if file.lower().endswith(('.yaml', '.yml')):
                    full_path = os.path.join(root, file)
                    try:
                        with open(full_path, 'r', encoding='utf-8') as f:
                            # 优先使用 C 加速 Loader，失败时降级 safe_load。
                            try:
                                template = yaml.load(f, Loader=yaml.CSafeLoader)
                            except (AttributeError, ImportError):
                                template = yaml.safe_load(f)
                                
                            if not template:
                                continue
                                
                            # 仅接收包含 id 且定义了请求节点的有效模板。
                            if 'id' in template and ('requests' in template or 'http' in template):
                                # 保存模板内容和来源路径，便于后续扫描与定位。
                                self.templates.append({
                                    'content': template,
                                    'file': file,
                                    'path': full_path
                                })
                                count += 1
                                
                                # 每加载 10 个模板上报一次进度，避免回调过于频繁。
                                if count % 10 == 0:
                                    if progress_callback:
                                        try:
                                            progress_callback(count)
                                        except:
                                            pass
                                    # 轻微让出 CPU，降低大批量加载时的卡顿感。
                                    time.sleep(0.01)
                            else:
                                debug_log(f"Template {file} rejected: Missing 'id' or 'requests'/'http'")
                                    
                    except Exception as e:
                        debug_log(f"Error loading template {full_path}: {e}")
                        continue
        
        elapsed = time.time() - start_time
        debug_log(f"Finished loading templates. Count: {len(self.templates)}. Duration: {elapsed:.2f}s")
        
        # 结束时再补发一次最终进度，保证前端拿到完整状态。
        if progress_callback:
             try:
                progress_callback(count)
             except:
                pass
                
        return len(self.templates)

    def scan(self, target, progress_callback=None, threads=25, pause_event=None, stop_check=None):
        """
        Scan a single target using pre-loaded templates.
        Uses threading to execute templates in parallel for speed.
        
        Args:
            target: The target URL
            progress_callback: Optional callback(current, total) to report progress
            threads: Number of concurrent threads
            pause_event: threading.Event to control pause/resume
            stop_check: callable that returns True if scan should stop
        """
        # 统一补全协议（http/https），避免模板拼接 URL 出错。
        target = self._normalize_target(target)
        
        debug_log(f"Starting scan for {target} with {threads} threads")
        findings = []
        
        # 若外部未预加载模板，则在扫描前自动加载一次。
        if not self.templates:
            self.load_templates()
            
        total_templates = len(self.templates)
        if total_templates == 0:
            debug_log(f"No templates loaded. Aborting scan for {target}")
            return findings

        scanned_count = 0
        
        # 复用 Session + 连接池，减少重复握手开销。
        session = requests.Session()
        adapter = HTTPAdapter(pool_connections=threads, pool_maxsize=threads)
        session.mount('http://', adapter)
        session.mount('https://', adapter)
        
        try:
            with ThreadPoolExecutor(max_workers=threads) as executor:
                # 为每个模板提交并发任务，并保留 future 到模板的映射。
                future_to_tmpl = {
                    executor.submit(self._scan_single_template, tmpl, target, session, pause_event, stop_check): tmpl 
                    for tmpl in self.templates
                }
                
                for future in as_completed(future_to_tmpl):
                    # 每轮先检查外部停止信号，支持任务中断。
                    if stop_check and stop_check():
                         debug_log(f"Scan stopped by signal for {target}")
                         break
                         
                    tmpl = future_to_tmpl[future]
                    try:
                        result = future.result()
                        if result:
                            findings.append(result)
                    except Exception as e:
                        debug_log(f"Exception scanning {target} with template {tmpl.get('file')}: {e}")
                    
                    scanned_count += 1
                    if progress_callback and scanned_count % 10 == 0:
                        try:
                            progress_callback(scanned_count, total_templates)
                            print(f"[Nuclei] Progress: {scanned_count}/{total_templates} templates scanned")
                        except:
                            pass
                            
        except RuntimeError as e:
            # 解释器关闭等场景下线程池可能不可用，降级串行执行兜底。
            debug_log(f"ThreadPool failed (interpreter shutdown?): {e}. Switching to sequential.")
            # 串行模式保持与并发模式一致的停止/暂停/进度语义。
            for tmpl in self.templates:
                if stop_check and stop_check():
                     break
                # 暂停时阻塞等待恢复，恢复后继续处理当前模板。
                if pause_event:
                    pause_event.wait()
                    
                try:
                    result = self._scan_single_template(tmpl, target, session, pause_event, stop_check)
                    if result:
                        findings.append(result)
                    scanned_count += 1
                    if progress_callback and scanned_count % 10 == 0:
                        try:
                            progress_callback(scanned_count, total_templates)
                            print(f"[Nuclei] Progress: {scanned_count}/{total_templates} templates scanned")
                        except:
                            pass
                except Exception as e:
                    pass
        except Exception as e:
            debug_log(f"Critical error in scan pool: {e}")
        finally:
            session.close()

        debug_log(f"Finished scan for {target}. Found {len(findings)} vulnerabilities.")
        return findings

    def _scan_single_template(self, tmpl, target, session=None, pause_event=None, stop_check=None):
        """
        Helper to run a single template against a target.
        Returns a finding dict if vulnerable, else None.
        """
        # 进入单模板前先检查停止信号，避免无效请求。
        if stop_check and stop_check():
            return None
            
        if pause_event:
            pause_event.wait()
            
        template = tmpl['content']
        file_name = tmpl['file']
        
        try:
            is_vuln, extracted = self.execute_template(template, target, session, pause_event, stop_check)
            if is_vuln:
                return {
                    'template_id': template.get('id'),
                    'name': template.get('info', {}).get('name'),
                    'severity': template.get('info', {}).get('severity'),
                    'description': template.get('info', {}).get('description', ''),
                    'extracted': extracted,
                    'file': file_name
                }
        except Exception as e:
            debug_log(f"Error in _scan_single_template for {file_name} on {target}: {e}")
            pass
            
        return None

    def execute_template(self, template, target, session=None, pause_event=None, stop_check=None):
        # 读取模板级 variables，统一转字符串，便于后续替换占位符。
        variables = template.get('variables', {})
        vars_map = {k: str(v) for k, v in variables.items()}
        
        # 同时兼容新旧字段名：http / requests。
        requests_list = template.get('http', template.get('requests', []))
        
        if not requests_list:
            return False, []
            
        for req in requests_list:
            # 每个请求块先初始化默认请求参数。
            method = 'GET'
            url = ''
            headers = {}
            body = None
            
            # raw 模式：按原始 HTTP 报文构造请求。
            if 'raw' in req and req['raw']:
                raw_data = req['raw'][0]
                try:
                    # 先替换模板变量，再解析 raw 报文。
                    for k, v in vars_map.items():
                        raw_data = raw_data.replace(f"{{{{{k}}}}}", v)
                        
                    parsed_req = self.parse_raw_request(raw_data, target)
                    if not parsed_req:
                        continue
                    method, url, headers, body = parsed_req
                except Exception as e:
                    debug_log(f"Error parsing raw request: {e}")
                    continue
            else:
                # 普通模式：从结构化字段读取 method/path/headers/body。
                method = req.get('method', 'GET') 
                paths = req.get('path', [])
                headers = req.get('headers', {})
                body = req.get('body', None)
                
                # 没有 UA 时补默认值，减少被目标站拦截概率。
                if 'User-Agent' not in headers:
                    headers['User-Agent'] = 'Satan-Collector-Scanner/1.0'
            
            # 统一得到要访问的目标 URL 列表：raw 直接用解析结果，普通模式按 path 生成。
            
            target_urls = []
            if 'raw' in req:
                target_urls.append(url)
            else:
                paths = req.get('path', [])
                for path in paths:
                    # path 中也支持 {{var}} 占位符替换。
                    for k, v in vars_map.items():
                        path = path.replace(f"{{{{{k}}}}}", v)
                        
                    # 目标缺协议时补 http://，避免 urljoin 行为异常。
                    if not target.startswith('http'):
                        target_prefix = 'http://' + target
                    else:
                        target_prefix = target
                        
                    target_base = target_prefix.rstrip('/')
                    
                    if '{{BaseURL}}' in path:
                        t_url = path.replace('{{BaseURL}}', target_base)
                    else:
                        t_url = urljoin(target_base + '/', path.lstrip('/'))
                    target_urls.append(t_url)

            # 非 raw 模式下，继续替换 headers/body 中的变量占位符。
            if 'raw' not in req:
                # headers 逐项替换，避免污染原字典。
                new_headers = {}
                for k, v in headers.items():
                    val = str(v)
                    for vk, vv in vars_map.items():
                        val = val.replace(f"{{{{{vk}}}}}", vv)
                    new_headers[k] = val
                headers = new_headers
                
                # body 若为字符串，同样执行变量替换。
                if body:
                    if isinstance(body, str):
                        for vk, vv in vars_map.items():
                            body = body.replace(f"{{{{{vk}}}}}", vv)

            for url in target_urls:
                # 每次发包前检查停止信号，保证取消能快速生效。
                if stop_check and stop_check():
                    return False, []
                
                if pause_event:
                    pause_event.wait()
                
                if stop_check and stop_check():
                    return False, []

                try:
                    # redirects/max-redirects 来自模板，控制重定向策略。
                    allow_redirects = req.get('redirects', False)
                    max_redirects = req.get('max-redirects', 10)
                    
                    if session:
                        # 复用外部 session，提高并发扫描的连接利用率。
                        session.max_redirects = max_redirects
                        response = session.request(
                            method=method,
                            url=url,
                            headers=headers,
                            data=body,
                            timeout=10, 
                            verify=False,
                            allow_redirects=allow_redirects
                        )
                    else:
                        response = requests.request(
                            method=method,
                            url=url,
                            headers=headers,
                            data=body,
                            timeout=10, # 单请求超时 10 秒，避免单点阻塞任务。
                            verify=False,
                            allow_redirects=allow_redirects
                        )
                    
                    # 匹配器判定是否命中漏洞。
                    matchers = req.get('matchers', [])
                    matchers_condition = req.get('matchers-condition', 'or').lower()
                    
                    is_vuln = self.check_matchers(matchers, matchers_condition, response)
                    
                    # 提取器提取证据，同时可回写新变量。
                    extractors = req.get('extractors', [])
                    extracted_data, new_vars = self.check_extractors(extractors, response)
                    
                    # 将提取出的命名变量注入 vars_map，供后续请求链使用。
                    if new_vars:
                        vars_map.update(new_vars)
                    
                    # 无 matcher 但有提取结果时，按“命中并成功提取”处理。
                    if not matchers and extracted_data:
                        is_vuln = True
                        
                    if is_vuln:
                        # 命中后立即返回，避免同模板继续发包造成冗余流量。
                        return True, extracted_data
                        
                except requests.exceptions.Timeout:
                    debug_log(f"Timeout scanning {url} with template {template.get('id')}")
                    continue
                except Exception as e:
                    # 单次请求异常不终止整个模板，继续尝试下一个 URL。
                    continue
                    
        return False, []

    def check_extractors(self, extractors, response):
        if not extractors:
            return [], {}
        
        results = []
        captured_vars = {}
        
        for extractor in extractors:
            type_ = extractor.get('type', 'regex')
            part = extractor.get('part', 'body')
            regexs = extractor.get('regex', [])
            group = extractor.get('group', 1) # regex 分组号，默认取第 1 组。
            name = extractor.get('name', '')
            internal = extractor.get('internal', False)
            
            # 指定从响应体、响应头或两者拼接内容中提取。
            content = ""
            if part == 'body':
                content = response.text
            elif part == 'header':
                content = str(response.headers)
            elif part == 'all':
                content = str(response.headers) + "\n\n" + response.text
            
            extracted_vals = []
            
            if type_ == 'regex':
                for regex in regexs:
                    try:
                        matches = re.finditer(regex, content, re.MULTILINE)
                        for match in matches:
                            try:
                                val = match.group(group)
                                if val:
                                    extracted_vals.append(val)
                            except IndexError:
                                pass
                    except:
                        pass
            
            elif type_ == 'kval':
                # kval 模式：按响应头键名提取对应值（忽略大小写）。
                kvals = extractor.get('kval', [])
                for k in kvals:
                    # 遍历所有响应头并匹配目标键。
                    for h_key, h_val in response.headers.items():
                        if h_key.lower() == k.lower():
                            extracted_vals.append(h_val)
                            
            elif type_ == 'json':
                # json 模式：按简化路径（如 .data.token）读取 JSON 字段。
                json_paths = extractor.get('json', [])
                try:
                    json_data = response.json()
                    for path in json_paths:
                        # 仅处理以 . 开头的层级路径表达式。
                        if path.startswith('.'):
                            parts = path.lstrip('.').split('.')
                            current = json_data
                            found = True
                            for p in parts:
                                if isinstance(current, dict) and p in current:
                                    current = current[p]
                                elif isinstance(current, list):
                                    # 当前节点是数组时，路径段需为合法索引。
                                    try:
                                        idx = int(p)
                                        if idx < len(current):
                                            current = current[idx]
                                        else:
                                            found = False; break
                                    except:
                                        found = False; break
                                else:
                                    found = False; break
                            
                            if found and current:
                                extracted_vals.append(str(current))
                except:
                    pass
            
            # name + 提取值存在时，写入变量池供后续请求引用。
            if name and extracted_vals:
                captured_vars[name] = extracted_vals[0]
            
            # internal=true 仅回写变量，不直接展示到最终结果。
            if not internal:
                results.extend(extracted_vals)
            
        return list(set(results)), captured_vars

    def parse_raw_request(self, raw_content, target):
        """
        Parse a raw HTTP request string into method, url, headers, body.
        Handles {{Hostname}} variable.
        """
        lines = raw_content.strip().splitlines()
        if not lines:
            return None
            
        # 解析请求行：METHOD PATH HTTP/1.1
        req_line = lines[0].split()
        if len(req_line) < 2:
            return None
        method = req_line[0]
        path = req_line[1]
        
        # 空行前是 headers，空行后是 body。
        headers = {}
        body = ""
        is_body = False
        
        for line in lines[1:]:
            if is_body:
                body += line + "\n"
                continue
                
            if line.strip() == "":
                is_body = True
                continue
                
            if ":" in line:
                key, value = line.split(":", 1)
                headers[key.strip()] = value.strip()
        
        # 去掉 body 末尾多余换行，避免请求体格式偏差。
        if body:
            body = body.rstrip()
            
        # 从目标 URL 推导 hostname/scheme，供 {{Hostname}}/{{BaseURL}} 替换。
        
        target_parsed = urllib3.util.parse_url(target)
        hostname = target_parsed.host
        if not hostname:
             # parse_url 未取到 host 时，按字符串兜底切分主机名。
             if "://" not in target:
                 hostname = target.split("/")[0]
             else:
                 hostname = target # 兜底保留原值，避免空 host 导致崩溃。
        
        # 默认按 http 组装，若目标带协议则沿用原协议。
        scheme = "http"
        if "://" in target:
            scheme = target.split("://")[0]
            
        base_url = f"{scheme}://{hostname}"
        
        # 替换 path 中内置占位符。
        path = path.replace("{{Hostname}}", hostname)
        path = path.replace("{{BaseURL}}", base_url)
        
        for k, v in headers.items():
            headers[k] = v.replace("{{Hostname}}", hostname).replace("{{BaseURL}}", base_url)
            
        if body:
            body = body.replace("{{Hostname}}", hostname).replace("{{BaseURL}}", base_url)

        # 组装最终请求 URL。
        full_url = f"{scheme}://{hostname}{path}"
        
        # raw 报文未声明 UA 时补默认值。
        if 'User-Agent' not in headers:
            headers['User-Agent'] = 'Satan-Collector-Scanner/1.0'
            
        return method, full_url, headers, body

    def check_matchers(self, matchers, condition, response):
        if not matchers:
            return False
            
        results = []
        for matcher in matchers:
            results.append(self.check_single_matcher(matcher, response))
            
        if condition == 'and':
            return all(results)
        else: # 默认按 or 语义，只要任一 matcher 命中即判定命中。
            return any(results)
        
    def check_single_matcher(self, matcher, response):
        type_ = matcher.get('type', 'word')
        words = matcher.get('words', [])
        part = matcher.get('part', 'body')
        condition = matcher.get('condition', 'or').lower()
        status_codes = matcher.get('status', [])
        regexs = matcher.get('regex', [])
        negative = matcher.get('negative', False)
        case_insensitive = matcher.get('case-insensitive', False)
        
        # 根据 part 选择匹配内容范围。
        content = ""
        if part == 'body':
            content = response.text
        elif part == 'header':
            content = str(response.headers)
        elif part == 'all':
            content = str(response.headers) + "\n\n" + response.text
            
        if case_insensitive and type_ != 'status':
            content = content.lower()
            
        result = False
        
        # 按 matcher 类型执行对应匹配逻辑。
        if type_ == 'status':
            result = response.status_code in status_codes
            
        elif type_ == 'word':
            results = []
            for word in words:
                # 按需做大小写归一化，再执行包含判断。
                check_word = word
                if case_insensitive:
                    check_word = word.lower()
                    
                if check_word in content:
                    results.append(True)
                else:
                    results.append(False)
            
            if condition == 'and':
                result = all(results)
            else:
                result = any(results)
                
        elif type_ == 'regex':
            results = []
            for regex in regexs:
                flags = re.MULTILINE
                if case_insensitive:
                    flags |= re.IGNORECASE
                    
                if re.search(regex, content, flags):
                    results.append(True)
                else:
                    results.append(False)
            
            if condition == 'and':
                result = all(results)
            else:
                result = any(results)
                
        elif type_ == 'dsl':
            dsl_expressions = matcher.get('dsl', [])
            results = []
            for dsl in dsl_expressions:
                if self.check_dsl_expression(dsl, response):
                    results.append(True)
                else:
                    results.append(False)
            
            if condition == 'and':
                result = all(results)
            else:
                result = any(results)
        
        # negative=true 时对结果取反。
        if negative:
            return not result
        return result

    def check_dsl_expression(self, expression, response):
        """
        Evaluate a DSL expression using Python's eval with a safe context.
        Translates Nuclei DSL syntax (&&, ||) to Python (and, or).
        """
        try:
            # 将 nuclei DSL 的 && / || 转换为 Python 可执行表达式。
            expr = expression.replace('&&', ' and ').replace('||', ' or ')
            
            # 注入响应上下文变量，供 DSL 表达式引用。
            status_code = response.status_code
            body = response.text
            header = str(response.headers)
            
            # 提供与 nuclei 常用 DSL 语义接近的辅助函数。
            def contains(text, search):
                if text is None: return False
                return str(search) in str(text)
                
            def icontains(text, search):
                if text is None: return False
                return str(search).lower() in str(text).lower()
                
            def regex(pattern, text):
                if text is None: return False
                return bool(re.search(pattern, str(text), re.MULTILINE))
                
            def to_lower(text):
                return str(text).lower() if text else ""
                
            def to_upper(text):
                return str(text).upper() if text else ""
                
            def len_func(obj):
                return len(obj) if obj else 0
                
            def md5(text):
                return hashlib.md5(str(text).encode()).hexdigest()
                
            def base64_decode(text):
                try:
                    return base64.b64decode(str(text)).decode()
                except:
                    return ""

            context = {
                "status_code": status_code,
                "body": body,
                "header": header,
                "all_headers": header,
                "content_type": response.headers.get('Content-Type', ''),
                "contains": contains,
                "icontains": icontains,
                "regex": regex,
                "len": len_func,
                "to_lower": to_lower,
                "to_upper": to_upper,
                "md5": md5,
                "base64_decode": base64_decode,
                "True": True,
                "False": False,
                "__builtins": None
            }
            
            # 在受限上下文中执行表达式，减少任意代码执行风险。
            return bool(eval(expr, {"__builtins__": None}, context))
            
        except Exception as e:
            # DSL 解析失败按未命中处理，避免中断整体扫描流程。
            return False
