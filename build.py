#!/usr/bin/env python3
"""
V2Ray 规则文件生成器
使用 Python 3.13 生成 geoip.dat 和 geosite.dat 文件
"""

import os
import sys
import re
import json
import hashlib
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import List, Set, Dict, Optional
from urllib.parse import urlparse
import requests
import ipaddress

# 数据源 URL
CHINA_DOMAINS_URL = "https://raw.githubusercontent.com/felixonmars/dnsmasq-china-list/master/accelerated-domains.china.conf"
GOOGLE_DOMAINS_URL = "https://raw.githubusercontent.com/felixonmars/dnsmasq-china-list/master/google.china.conf"
APPLE_DOMAINS_URL = "https://raw.githubusercontent.com/felixonmars/dnsmasq-china-list/master/apple.china.conf"
EASYLISTCHINA_EASYLIST_REJECT_URL = "https://easylist-downloads.adblockplus.org/easylistchina+easylist.txt"
PETERLOWE_REJECT_URL = "https://pgl.yoyo.org/adservers/serverlist.php?hostformat=hosts&showintro=1&mimetype=plaintext"
ADGUARD_DNS_REJECT_URL = "https://adguardteam.github.io/AdGuardSDNSFilter/Filters/filter.txt"
DANPOLLOCK_REJECT_URL = "https://someonewhocares.org/hosts/hosts"
CUSTOM_DIRECT = "https://raw.githubusercontent.com/Loyalsoldier/domain-list-custom/release/cn.txt"
CUSTOM_PROXY = "https://raw.githubusercontent.com/Loyalsoldier/domain-list-custom/release/geolocation-!cn.txt"
WIN_SPY = "https://raw.githubusercontent.com/crazy-max/WindowsSpyBlocker/master/data/hosts/spy.txt"
WIN_UPDATE = "https://raw.githubusercontent.com/crazy-max/WindowsSpyBlocker/master/data/hosts/update.txt"
WIN_EXTRA = "https://raw.githubusercontent.com/crazy-max/WindowsSpyBlocker/master/data/hosts/extra.txt"
GEOIP_DAT_URL = "https://github.com/Loyalsoldier/geoip/raw/release/geoip.dat"


class DomainProcessor:
    """域名处理器"""
    
    @staticmethod
    def extract_domains_from_dnsmasq(content: str) -> List[str]:
        """从 dnsmasq 配置文件中提取域名"""
        domains = []
        for line in content.split('\n'):
            match = re.match(r'^server=/([^/]+)/', line.strip())
            if match:
                domains.append(match.group(1))
        return domains
    
    @staticmethod
    def extract_domains_from_custom_list(content: str, exclude_cn: bool = False) -> List[str]:
        """从自定义列表文件中提取域名"""
        domains = []
        for line in content.split('\n'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            # 匹配 domain:example.com 或 domain:example.com:@cn 格式
            match = re.match(r'^domain:([^:@]+)', line)
            if match:
                if exclude_cn and ':@cn' in line:
                    continue
                domains.append(match.group(1))
        return domains
    
    @staticmethod
    def extract_reserve_rules(content: str, exclude_cn: bool = False) -> List[str]:
        """提取 full、regexp、keyword 类型的规则"""
        rules = []
        for line in content.split('\n'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if exclude_cn and ':@cn' in line:
                continue
            match = re.match(r'^((full|regexp|keyword):[^:]+)', line)
            if match:
                rules.append(match.group(1))
        return rules
    
    @staticmethod
    def extract_domains_from_easylist(content: str) -> List[str]:
        """从 EasyList 格式中提取域名"""
        domains = []
        for line in content.split('\n'):
            line = line.strip()
            if not line:
                continue
            # 匹配 ||example.com^ 格式
            match = re.match(r'^\|\|([-_0-9a-zA-Z]+(\.[-_0-9a-zA-Z]+){1,64})\^$', line)
            if match:
                domain = match.group(1)
                # 排除 IP 地址
                if not re.match(r'^[0-9]{1,3}(\.[0-9]{1,3}){3}$', domain):
                    domains.append(domain)
        return domains
    
    @staticmethod
    def extract_domains_from_hosts(content: str) -> List[str]:
        """从 hosts 文件中提取域名"""
        domains = []
        for line in content.split('\n'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            # 匹配 127.0.0.1 example.com 格式
            match = re.match(r'^127\.0\.0\.1\s+([-_0-9a-zA-Z]+(\.[-_0-9a-zA-Z]+){1,64})', line)
            if match:
                domains.append(match.group(1))
        return domains
    
    @staticmethod
    def extract_domains_from_gfwlist(content: str) -> List[str]:
        """从 GFWList 转换后的文本中提取域名"""
        domains = []
        for line in content.split('\n'):
            line = line.strip()
            if not line:
                continue
            # 匹配有效的域名格式（3-255 字符）
            match = re.match(r'^((?=^.{3,255})[a-zA-Z0-9][-_a-zA-Z0-9]{0,62}(\.[a-zA-Z0-9][-_a-zA-Z0-9]{0,62})+)', line)
            if match:
                domains.append(match.group(1))
        return domains
    
    @staticmethod
    def is_valid_domain(domain: str) -> bool:
        """验证域名格式是否有效"""
        if not domain or len(domain) > 255:
            return False
        # 匹配域名格式
        pattern = r'^((?=^.{1,255})[a-zA-Z0-9][-_a-zA-Z0-9]{0,62}(\.[a-zA-Z0-9][-_a-zA-Z0-9]{0,62})*)$'
        return bool(re.match(pattern, domain))
    
    @staticmethod
    def find_redundant_domains(domains: List[str], show_progress: bool = True) -> Set[str]:
        """查找冗余域名（子域名已包含在父域名中）- 优化版本"""
        # 去重并转换为集合以便快速查找
        unique_domains = list(set(domains))
        total = len(unique_domains)
        
        if total == 0:
            return set()
        
        # 按长度排序，短的在前（父域名通常更短）
        sorted_domains = sorted(unique_domains, key=len)
        # 使用集合以便 O(1) 查找
        domain_set = set(sorted_domains)
        redundant = set()
        
        if show_progress:
            print(f"  正在检查 {total} 个域名...")
            import time
            start_time = time.time()
        
        # 使用更高效的算法：对于每个域名，检查其所有可能的父域名
        # 只检查长度更短的域名（父域名）
        for i, domain in enumerate(sorted_domains):
            if domain in redundant:
                continue
            
            if show_progress:
                if (i + 1) % 5000 == 0 or i == 0:
                    elapsed = time.time() - start_time if show_progress else 0
                    rate = (i + 1) / elapsed if elapsed > 0 else 0
                    remaining = (total - i - 1) / rate if rate > 0 else 0
                    print(f"  已处理: {i + 1}/{total} ({(i + 1) * 100 // total}%) - "
                          f"预计剩余: {int(remaining)}秒" if remaining > 0 else "")
            
            # 检查所有可能的父域名（从第二个部分开始）
            parts = domain.split('.')
            # 只检查长度更短的父域名
            for j in range(1, len(parts)):
                parent = '.'.join(parts[j:])
                # 只检查长度更短的域名（父域名应该更短）
                if len(parent) < len(domain) and parent in domain_set:
                    redundant.add(domain)
                    break
        
        if show_progress:
            elapsed = time.time() - start_time if show_progress else 0
            print(f"  找到 {len(redundant)} 个冗余域名 (耗时: {int(elapsed)}秒)")
        
        return redundant
    
    @staticmethod
    def remove_redundant(domains: List[str], show_progress: bool = True) -> List[str]:
        """移除冗余域名"""
        if not domains:
            return domains
        
        print(f"  检查 {len(domains)} 个域名中的冗余...")
        redundant = DomainProcessor.find_redundant_domains(domains, show_progress)
        result = [d for d in domains if d not in redundant]
        print(f"  移除冗余后剩余 {len(result)} 个域名")
        return result
    
    @staticmethod
    def load_force_proxy_domains(blacklist_file: str = "force-proxy-domains.txt") -> Set[str]:
        """加载必须走代理的域名黑名单"""
        blacklist = set()
        blacklist_path = Path(blacklist_file)
        
        if not blacklist_path.exists():
            return blacklist
        
        with open(blacklist_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                # 跳过空行和注释
                if not line or line.startswith('#'):
                    continue
                blacklist.add(line.lower())
        
        return blacklist
    
    @staticmethod
    def load_force_proxy_patterns(pattern_file: str = "force-proxy-patterns.txt") -> List[re.Pattern]:
        """加载必须走代理的域名模式（正则表达式）"""
        patterns = []
        pattern_path = Path(pattern_file)
        
        if not pattern_path.exists():
            return patterns
        
        with open(pattern_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                # 跳过空行和注释
                if not line or line.startswith('#'):
                    continue
                try:
                    # 编译正则表达式
                    pattern = re.compile(line, re.IGNORECASE)
                    patterns.append(pattern)
                except re.error as e:
                    print(f"  警告: 无效的正则表达式 '{line}': {e}")
        
        return patterns
    
    @staticmethod
    def match_wildcard(domain: str, pattern: str) -> bool:
        """匹配通配符模式（如 *.google.com）"""
        # 将通配符模式转换为正则表达式
        pattern_regex = pattern.replace('.', r'\.').replace('*', r'.*')
        pattern_regex = f'^{pattern_regex}$'
        try:
            return bool(re.match(pattern_regex, domain, re.IGNORECASE))
        except:
            return False
    
    @staticmethod
    def filter_force_proxy_domains(direct_domains: List[str], proxy_domains: List[str]) -> tuple[List[str], List[str]]:
        """
        从直连域名中过滤出必须走代理的域名（优化版本）
        
        Returns:
            (过滤后的直连域名列表, 更新后的代理域名列表)
        """
        import time
        
        # 加载黑名单和模式
        blacklist = DomainProcessor.load_force_proxy_domains()
        patterns = DomainProcessor.load_force_proxy_patterns()
        
        if not blacklist and not patterns:
            return direct_domains, proxy_domains
        
        print("正在过滤必须走代理的域名...")
        print(f"  加载了 {len(blacklist)} 个黑名单域名和 {len(patterns)} 个匹配模式")
        start_time = time.time()
        
        # 优化：分离精确匹配和通配符匹配
        exact_blacklist = set()
        wildcard_blacklist = []
        wildcard_patterns = []
        
        for black_domain in blacklist:
            if '*' in black_domain:
                # 预编译通配符模式
                pattern_regex = black_domain.replace('.', r'\.').replace('*', r'.*')
                pattern_regex = f'^{pattern_regex}$'
                try:
                    wildcard_patterns.append(re.compile(pattern_regex, re.IGNORECASE))
                    wildcard_blacklist.append(black_domain)
                except:
                    pass
            else:
                exact_blacklist.add(black_domain.lower())
        
        # 创建精确匹配的快速查找集合（包括所有可能的父域名）
        exact_match_set = set()
        for black_domain in exact_blacklist:
            exact_match_set.add(black_domain)
            # 添加所有可能的子域名匹配
            parts = black_domain.split('.')
            for i in range(len(parts)):
                exact_match_set.add('.'.join(parts[i:]))
        
        filtered_direct = []
        moved_to_proxy = []
        proxy_set = set(d.lower() for d in proxy_domains)
        total = len(direct_domains)
        
        # 处理每个域名
        for i, domain in enumerate(direct_domains):
            if (i + 1) % 10000 == 0:
                elapsed = time.time() - start_time
                rate = (i + 1) / elapsed if elapsed > 0 else 0
                remaining = (total - i - 1) / rate if rate > 0 else 0
                print(f"  已处理: {i + 1}/{total} ({(i + 1) * 100 // total}%) - "
                      f"预计剩余: {int(remaining)}秒" if remaining > 0 else "")
            
            domain_lower = domain.lower()
            should_proxy = False
            
            # 1. 快速精确匹配检查（O(1)）
            if domain_lower in exact_match_set:
                should_proxy = True
            # 2. 检查是否以黑名单中的某个域名为后缀（快速检查）
            elif any(domain_lower.endswith('.' + bd) or domain_lower == bd for bd in exact_blacklist):
                should_proxy = True
            # 3. 通配符模式匹配（只在前面都不匹配时执行）
            elif wildcard_patterns:
                for pattern in wildcard_patterns:
                    if pattern.match(domain_lower):
                        should_proxy = True
                        break
            # 4. 正则表达式模式匹配（只在前面都不匹配时执行）
            if not should_proxy and patterns:
                for pattern in patterns:
                    if pattern.match(domain_lower):
                        should_proxy = True
                        break
            
            if should_proxy:
                moved_to_proxy.append(domain)
                if domain_lower not in proxy_set:
                    proxy_domains.append(domain)
                    proxy_set.add(domain_lower)
            else:
                filtered_direct.append(domain)
        
        elapsed = time.time() - start_time
        print(f"  从直连列表中移除了 {len(moved_to_proxy)} 个域名到代理列表 (耗时: {int(elapsed)}秒)")
        if moved_to_proxy and len(moved_to_proxy) <= 20:
            print(f"  移除的域名示例: {', '.join(moved_to_proxy[:10])}")
        elif moved_to_proxy:
            print(f"  移除的域名示例: {', '.join(moved_to_proxy[:10])} ... (共{len(moved_to_proxy)}个)")
        
        return filtered_direct, proxy_domains


class DataCollector:
    """数据收集器"""
    
    def __init__(self, cache_dir: Optional[str] = None):
        self.cache_dir = cache_dir or tempfile.mkdtemp()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def download(self, url: str) -> str:
        """下载文件内容"""
        cache_file = os.path.join(self.cache_dir, hashlib.md5(url.encode()).hexdigest())
        if os.path.exists(cache_file):
            with open(cache_file, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
        
        print(f"正在下载: {url}")
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            content = response.text
            with open(cache_file, 'w', encoding='utf-8', errors='ignore') as f:
                f.write(content)
            return content
        except Exception as e:
            print(f"下载失败 {url}: {e}")
            return ""
    
    def collect_direct_domains(self) -> List[str]:
        """收集直连域名"""
        domains = []
        
        # 从中国大陆域名列表获取
        china_content = self.download(CHINA_DOMAINS_URL)
        domains.extend(DomainProcessor.extract_domains_from_dnsmasq(china_content))
        
        # 从自定义列表获取
        custom_content = self.download(CUSTOM_DIRECT)
        domains.extend(DomainProcessor.extract_domains_from_custom_list(custom_content))
        
        return domains
    
    def collect_proxy_domains(self, gfwlist_content: Optional[str] = None) -> List[str]:
        """收集代理域名"""
        domains = []
        
        # 从 GFWList 获取（如果提供了内容）
        if gfwlist_content:
            domains.extend(DomainProcessor.extract_domains_from_gfwlist(gfwlist_content))
        
        # 从 Google 和 Apple 域名列表获取
        google_content = self.download(GOOGLE_DOMAINS_URL)
        domains.extend(DomainProcessor.extract_domains_from_dnsmasq(google_content))
        
        apple_content = self.download(APPLE_DOMAINS_URL)
        domains.extend(DomainProcessor.extract_domains_from_dnsmasq(apple_content))
        
        # 从自定义代理列表获取
        custom_content = self.download(CUSTOM_PROXY)
        domains.extend(DomainProcessor.extract_domains_from_custom_list(custom_content, exclude_cn=True))
        
        return domains
    
    def collect_reject_domains(self) -> List[str]:
        """收集广告域名"""
        domains = []
        
        # 从 EasyList 获取
        easylist_content = self.download(EASYLISTCHINA_EASYLIST_REJECT_URL)
        domains.extend(DomainProcessor.extract_domains_from_easylist(easylist_content))
        
        # 从 AdGuard DNS Filter 获取
        adguard_content = self.download(ADGUARD_DNS_REJECT_URL)
        domains.extend(DomainProcessor.extract_domains_from_easylist(adguard_content))
        
        # 从 Peter Lowe 获取
        peterlowe_content = self.download(PETERLOWE_REJECT_URL)
        domains.extend(DomainProcessor.extract_domains_from_hosts(peterlowe_content))
        
        # 从 Dan Pollock 获取
        danpollock_content = self.download(DANPOLLOCK_REJECT_URL)
        # 跳过第一行注释
        lines = danpollock_content.split('\n')[1:]
        domains.extend(DomainProcessor.extract_domains_from_hosts('\n'.join(lines)))
        
        return domains
    
    def collect_reserve_rules(self) -> tuple[List[str], List[str]]:
        """收集保留规则（full、regexp、keyword）"""
        direct_reserve = []
        proxy_reserve = []
        
        custom_direct_content = self.download(CUSTOM_DIRECT)
        direct_reserve.extend(DomainProcessor.extract_reserve_rules(custom_direct_content))
        
        custom_proxy_content = self.download(CUSTOM_PROXY)
        proxy_reserve.extend(DomainProcessor.extract_reserve_rules(custom_proxy_content, exclude_cn=True))
        
        return direct_reserve, proxy_reserve
    
    def collect_windows_domains(self) -> tuple[List[str], List[str], List[str]]:
        """收集 Windows 相关域名"""
        spy_content = self.download(WIN_SPY)
        update_content = self.download(WIN_UPDATE)
        extra_content = self.download(WIN_EXTRA)
        
        spy_domains = DomainProcessor.extract_domains_from_hosts(spy_content)
        update_domains = DomainProcessor.extract_domains_from_hosts(update_content)
        extra_domains = DomainProcessor.extract_domains_from_hosts(extra_content)
        
        return spy_domains, update_domains, extra_domains


def generate_sha256sum(file_path: str) -> str:
    """生成文件的 SHA256 校验和"""
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b''):
            sha256.update(chunk)
    return sha256.hexdigest()


def main():
    """主函数"""
    import sys
    
    # 检查是否有快速模式参数
    skip_redundant = '--skip-redundant' in sys.argv or '-s' in sys.argv
    
    print("开始生成 V2Ray 规则文件...")
    if skip_redundant:
        print("⚠️  快速模式：跳过冗余域名检查")
    
    # 创建输出目录
    output_dir = Path("publish")
    output_dir.mkdir(exist_ok=True)
    
    # 收集数据
    collector = DataCollector()
    
    print("正在收集域名数据...")
    direct_domains = collector.collect_direct_domains()
    
    # 尝试获取 GFWList（可选）
    gfwlist_content = None
    gfwlist_path = Path("gfwlist.txt")
    if gfwlist_path.exists():
        print("使用本地 GFWList 文件")
        gfwlist_content = gfwlist_path.read_text(encoding='utf-8', errors='ignore')
    
    proxy_domains = collector.collect_proxy_domains(gfwlist_content)
    reject_domains = collector.collect_reject_domains()
    direct_reserve, proxy_reserve = collector.collect_reserve_rules()
    win_spy, win_update, win_extra = collector.collect_windows_domains()
    
    print(f"收集到 {len(direct_domains)} 个直连域名")
    print(f"收集到 {len(proxy_domains)} 个代理域名")
    print(f"收集到 {len(reject_domains)} 个广告域名")
    
    # 处理域名：去重、移除冗余
    print("正在处理域名...")
    direct_domains = sorted(set(direct_domains), key=str.lower)
    proxy_domains = sorted(set(proxy_domains), key=str.lower)
    reject_domains = sorted(set(reject_domains), key=str.lower)
    
    # 移除需要删除的域名（如果存在）
    remove_direct_path = Path("direct-need-to-remove.txt")
    remove_proxy_path = Path("proxy-need-to-remove.txt")
    remove_reject_path = Path("reject-need-to-remove.txt")
    
    if remove_direct_path.exists():
        print("移除指定的直连域名")
        to_remove = set(remove_direct_path.read_text(encoding='utf-8', errors='ignore').strip().split('\n'))
        direct_domains = [d for d in direct_domains if d not in to_remove]
    
    if remove_proxy_path.exists():
        print("移除指定的代理域名")
        to_remove = set(remove_proxy_path.read_text(encoding='utf-8', errors='ignore').strip().split('\n'))
        proxy_domains = [d for d in proxy_domains if d not in to_remove]
    
    if remove_reject_path.exists():
        print("移除指定的广告域名")
        to_remove = set(remove_reject_path.read_text(encoding='utf-8', errors='ignore').strip().split('\n'))
        reject_domains = [d for d in reject_domains if d not in to_remove]
    
    # 过滤必须走代理的域名（从直连列表中移除）
    direct_domains, proxy_domains = DomainProcessor.filter_force_proxy_domains(direct_domains, proxy_domains)
    
    # 移除冗余域名
    if not skip_redundant:
        print("正在移除冗余域名...")
        print("处理直连域名...")
        direct_domains = DomainProcessor.remove_redundant(direct_domains, show_progress=True)
        print("处理代理域名...")
        proxy_domains = DomainProcessor.remove_redundant(proxy_domains, show_progress=True)
        print("处理广告域名...")
        reject_domains = DomainProcessor.remove_redundant(reject_domains, show_progress=True)
    else:
        print("跳过冗余域名检查（快速模式）")
    
    # 过滤有效域名（但保留 full、regexp、keyword 规则）
    def is_valid_or_rule(domain: str) -> bool:
        if domain.startswith(('full:', 'regexp:', 'keyword:')):
            return True
        return DomainProcessor.is_valid_domain(domain)
    
    direct_domains = [d for d in direct_domains if is_valid_or_rule(d)]
    proxy_domains = [d for d in proxy_domains if is_valid_or_rule(d)]
    reject_domains = [d for d in reject_domains if is_valid_or_rule(d)]
    
    # 添加保留规则
    direct_domains.extend(direct_reserve)
    proxy_domains.extend(proxy_reserve)
    
    # 生成文本列表文件
    print("正在生成文本列表文件...")
    (output_dir / "direct-list.txt").write_text('\n'.join(direct_domains), encoding='utf-8')
    (output_dir / "proxy-list.txt").write_text('\n'.join(proxy_domains), encoding='utf-8')
    (output_dir / "reject-list.txt").write_text('\n'.join(reject_domains), encoding='utf-8')
    (output_dir / "win-spy.txt").write_text('\n'.join(win_spy), encoding='utf-8')
    (output_dir / "win-update.txt").write_text('\n'.join(win_update), encoding='utf-8')
    (output_dir / "win-extra.txt").write_text('\n'.join(win_extra), encoding='utf-8')
    
    # 下载 geoip.dat
    print("正在下载 geoip.dat...")
    geoip_data = collector.session.get(GEOIP_DAT_URL, timeout=30).content
    (output_dir / "geoip.dat").write_bytes(geoip_data)
    
    # 生成 geosite.dat
    print("正在生成 geosite.dat...")
    try:
        from geosite_generator import generate_geosite_from_data_dir
        import zipfile
        import shutil
        
        # 下载 domain-list-community 的 data 目录
        print("正在下载 domain-list-community 数据...")
        community_zip_url = "https://github.com/v2fly/domain-list-community/archive/refs/heads/master.zip"
        community_zip_path = os.path.join(collector.cache_dir, "domain-list-community.zip")
        
        if not os.path.exists(community_zip_path):
            print(f"正在下载: {community_zip_url}")
            response = collector.session.get(community_zip_url, timeout=60)
            response.raise_for_status()
            with open(community_zip_path, 'wb') as f:
                f.write(response.content)
        
        # 解压到临时目录
        temp_data_dir = os.path.join(collector.cache_dir, "domain-list-community-data")
        if os.path.exists(temp_data_dir):
            shutil.rmtree(temp_data_dir)
        os.makedirs(temp_data_dir, exist_ok=True)
        
        with zipfile.ZipFile(community_zip_path, 'r') as zip_ref:
            # 只解压 data 目录
            for member in zip_ref.namelist():
                if member.startswith('domain-list-community-master/data/') and not member.endswith('/'):
                    # 提取文件名（去掉路径前缀）
                    filename = member.replace('domain-list-community-master/data/', '')
                    if filename:
                        file_path = os.path.join(temp_data_dir, filename)
                        os.makedirs(os.path.dirname(file_path), exist_ok=True)
                        with zip_ref.open(member) as source, open(file_path, 'wb') as target:
                            target.write(source.read())
        
        # 更新我们自定义的类别文件
        print("正在更新自定义类别...")
        (Path(temp_data_dir) / "cn").write_text('\n'.join(direct_domains), encoding='utf-8')
        (Path(temp_data_dir) / "geolocation-!cn").write_text('\n'.join(proxy_domains), encoding='utf-8')
        (Path(temp_data_dir) / "category-ads-all").write_text('\n'.join(reject_domains), encoding='utf-8')
        
        china_domains = DomainProcessor.extract_domains_from_dnsmasq(
            collector.download(CHINA_DOMAINS_URL)
        )
        (Path(temp_data_dir) / "china-list").write_text('\n'.join(china_domains), encoding='utf-8')
        
        google_domains = DomainProcessor.extract_domains_from_dnsmasq(
            collector.download(GOOGLE_DOMAINS_URL)
        )
        (Path(temp_data_dir) / "google-cn").write_text('\n'.join([f"full:{d}" for d in google_domains]), encoding='utf-8')
        
        apple_domains = DomainProcessor.extract_domains_from_dnsmasq(
            collector.download(APPLE_DOMAINS_URL)
        )
        (Path(temp_data_dir) / "apple-cn").write_text('\n'.join([f"full:{d}" for d in apple_domains]), encoding='utf-8')
        
        (Path(temp_data_dir) / "win-spy").write_text('\n'.join(win_spy), encoding='utf-8')
        (Path(temp_data_dir) / "win-update").write_text('\n'.join(win_update), encoding='utf-8')
        (Path(temp_data_dir) / "win-extra").write_text('\n'.join(win_extra), encoding='utf-8')
        
        # 从整个 data 目录生成 geosite.dat（包含所有类别，如 category-public-tracker）
        print("正在从 data 目录生成 geosite.dat...")
        generate_geosite_from_data_dir(temp_data_dir, str(output_dir / "geosite.dat"))
        
        # 生成校验文件
        geosite_sha256 = generate_sha256sum(str(output_dir / "geosite.dat"))
        (output_dir / "geosite.dat.sha256sum").write_text(
            f"{geosite_sha256}  geosite.dat\n", encoding='utf-8'
        )
        print(f"✅ geosite.dat 生成完成")
        print(f"geosite.dat SHA256: {geosite_sha256}")
    except ImportError as e:
        print(f"警告: 无法导入 geosite_generator: {e}")
        print("跳过 geosite.dat 生成")
    except Exception as e:
        print(f"❌ 生成 geosite.dat 失败: {e}")
        print("提示: 如果格式不正确，可以下载官方文件:")
        print("https://github.com/Loyalsoldier/v2ray-rules-dat/releases/latest/download/geosite.dat")
    
    # 生成校验文件
    print("正在生成校验文件...")
    geoip_sha256 = generate_sha256sum(str(output_dir / "geoip.dat"))
    (output_dir / "geoip.dat.sha256sum").write_text(f"{geoip_sha256}  geoip.dat\n", encoding='utf-8')
    
    print(f"\n生成完成！文件保存在 {output_dir} 目录")
    print(f"geoip.dat SHA256: {geoip_sha256}")


if __name__ == "__main__":
    main()

