import shutil
import subprocess
import xml.etree.ElementTree as ET
import logging
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class NmapScanner:
    def __init__(self, nmap_path: str = "nmap"):
        self.nmap_path = shutil.which(nmap_path) or nmap_path

    def is_available(self) -> bool:
        """Check if nmap is available in the system."""
        return shutil.which(self.nmap_path) is not None

    def scan(self, target: str, ports: Optional[str] = None, arguments: str = "-sS -sV -T4", progress_callback=None, timeout: float = 1.0, max_workers: int = 50) -> Dict[str, Any]:
        """
        Run nmap scan against a target.
        If nmap is not available, fallback to socket scan.
        """
        if self.is_available():
            try:
                return self._scan_with_nmap(target, ports, arguments)
            except Exception as e:
                logger.error(f"Nmap scan failed: {e}. Falling back to socket scan.")
                return self.scan_with_socket(target, ports, progress_callback, timeout, max_workers)
        else:
            logger.info("Nmap not found. Using socket scan.")
            return self.scan_with_socket(target, ports, progress_callback, timeout, max_workers)

    def _scan_with_nmap(self, target: str, ports: Optional[str] = None, arguments: str = "-sS -sV -T4") -> Dict[str, Any]:
        cmd = [self.nmap_path, "-oX", "-"]
        
        if ports:
            cmd.extend(["-p", ports])
            
        if arguments:
            cmd.extend(arguments.split())
            
        cmd.append(target)

        try:
            logger.info(f"Running nmap command: {' '.join(cmd)}")
            process = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
                timeout=300
            )
            return self._parse_xml(process.stdout)
        except subprocess.TimeoutExpired:
            logger.error(f"Nmap scan timed out for {target}")
            raise
        except subprocess.CalledProcessError as e:
            logger.error(f"Nmap scan failed: {e.stderr}")
            raise RuntimeError(f"Nmap scan failed: {e.stderr}")
        except Exception as e:
            logger.error(f"Error running nmap: {str(e)}")
            raise

    def scan_with_socket(self, target: str, ports: Optional[str] = None, progress_callback=None, timeout: float = 1.0, max_workers: int = 50) -> Dict[str, Any]:
        """
        Fallback scan using python socket.
        """
        port_list = []
        if not ports:
            common_ports = [
                20, 21, 22, 23, 25, 53, 69, 80, 88, 110, 111, 135, 137, 138, 139, 143, 161, 162, 389, 443, 445, 
                465, 514, 587, 636, 808, 993, 995, 1080, 1433, 1521, 1723, 3306, 3389, 5432, 5900, 5984, 6379, 
                7001, 8000, 8080, 8081, 8088, 8443, 8888, 9000, 9090, 9200, 11211, 27017
            ]
            port_list = sorted(common_ports)
        else:
            try:
                for part in str(ports).split(','):
                    part = part.strip()
                    if not part: continue
                    if '-' in part:
                        start, end = map(int, part.split('-'))
                        if end - start > 1000:
                            logger.warning("Socket scan range too large, limiting to first 1000 ports")
                            end = start + 1000
                        port_list.extend(range(start, end + 1))
                    else:
                        if part.isdigit():
                            port_list.append(int(part))
            except:
                port_list = [80, 443]

        port_list = sorted(list(set(port_list)))
        
        result = {
            "target": target,
            "scan_info": {"method": "socket", "ports": len(port_list)},
            "open": [],
            "closed": [],
            "metadata": {}
        }

        total_ports = len(port_list)
        processed = 0
        lock = threading.Lock()

        def check_port(port):
            nonlocal processed
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(timeout) 
                res = sock.connect_ex((target, port))
                sock.close()
                
                with lock:
                    processed += 1
                    if progress_callback:
                        progress_callback(processed, total_ports)
                    
                    if res == 0:
                        return port, True
                return port, False
            except:
                with lock:
                    processed += 1
                return port, False

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(check_port, p) for p in port_list]
            for future in futures:
                try:
                    port, is_open = future.result()
                    if is_open:
                        service = self._guess_service(port)
                        result["open"].append({
                            "port": port,
                            "protocol": "tcp",
                            "service": service,
                            "state": "open",
                            "reason": "syn-ack"
                        })
                except Exception:
                    pass
                    
        return result

    def _guess_service(self, port):
        common_ports = {
            21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns", 80: "http",
            443: "https", 445: "smb", 3306: "mysql", 3389: "rdp", 5432: "postgresql",
            6379: "redis", 8080: "http-proxy", 27017: "mongodb"
        }
        return common_ports.get(port, "unknown")

    def _parse_xml(self, xml_content: str) -> Dict[str, Any]:
        """Parse Nmap XML output."""
        try:
            root = ET.fromstring(xml_content)
            result = {
                "target": "",
                "scan_info": {},
                "open": [],
                "closed": [],
                "metadata": {}
            }
            host = root.find("host")
            if host is None:
                return result
            addresses = host.findall("address")
            for addr in addresses:
                addr_type = addr.get("addrtype")
                addr_val = addr.get("addr")
                if addr_type == "ipv4":
                    result["ip"] = addr_val
                elif addr_type == "mac":
                    result["mac"] = addr_val

            hostnames = host.find("hostnames")
            if hostnames is not None:
                result["hostnames"] = [hn.get("name") for hn in hostnames.findall("hostname")]
            ports_elem = host.find("ports")
            if ports_elem is not None:
                for port_elem in ports_elem.findall("port"):
                    port_id = int(port_elem.get("portid"))
                    protocol = port_elem.get("protocol")
                    
                    state_elem = port_elem.find("state")
                    state = state_elem.get("state") if state_elem is not None else "unknown"
                    
                    service_elem = port_elem.find("service")
                    service_name = service_elem.get("name") if service_elem is not None else "unknown"
                    product = service_elem.get("product") if service_elem is not None else ""
                    version = service_elem.get("version") if service_elem is not None else ""
                    
                    full_service = service_name
                    if product:
                        full_service += f" ({product} {version})".strip()

                    port_info = {
                        "port": port_id,
                        "protocol": protocol,
                        "service": full_service,
                        "state": state
                    }

                    if state == "open":
                        result["open"].append(port_info)
                    else:
                        result["closed"].append(port_info)

            return result
        except ET.ParseError as e:
            logger.error(f"Failed to parse nmap XML: {e}")
            raise ValueError(f"Invalid XML output from nmap: {e}")
