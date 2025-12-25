"""
geoip.dat 生成器
从 IP 范围列表生成 geoip.dat 文件
"""

import os
import struct
import ipaddress
from typing import List, Dict, Tuple
from pathlib import Path


class GeoIPGenerator:
    """geoip.dat 文件生成器"""
    
    # V2Ray geoip.dat 文件格式：
    # 文件头: "V2RAY\x00\x00" (8 bytes)
    # 然后是一个 protobuf 消息，包含多个 GeoIPEntry
    
    def __init__(self):
        self.magic = b'V2RAY\x00\x00'
    
    def generate(self, entries: Dict[str, List[Tuple[str, str]]], output_path: str):
        """
        生成 geoip.dat 文件
        
        Args:
            entries: 字典，键为类别名（如 'cn', 'us'），值为 IP 范围列表，每个元组为 (start_ip, end_ip)
            output_path: 输出文件路径
        """
        # 注意：完整的实现需要使用 v2ray-core 的 protobuf 定义
        # 这里提供一个简化版本
        
        with open(output_path, 'wb') as f:
            # 写入文件头
            f.write(self.magic)
            
            # 写入条目数量
            self._write_varint(f, len(entries))
            
            # 写入每个条目
            for country_code, ip_ranges in entries.items():
                self._write_entry(f, country_code, ip_ranges)
        
        print(f"已生成 geoip.dat: {output_path} ({os.path.getsize(output_path)} bytes)")
    
    def _write_varint(self, f, value: int):
        """写入变长整数（protobuf varint 格式）"""
        while value > 0x7F:
            f.write(bytes([(value & 0x7F) | 0x80]))
            value >>= 7
        f.write(bytes([value & 0x7F]))
    
    def _write_string(self, f, s: str):
        """写入字符串（长度 + 内容）"""
        s_bytes = s.encode('utf-8')
        self._write_varint(f, len(s_bytes))
        f.write(s_bytes)
    
    def _write_entry(self, f, country_code: str, ip_ranges: List[Tuple[str, str]]):
        """写入一个条目"""
        # 国家代码字段 (field 1)
        country_bytes = country_code.encode('utf-8')
        self._write_varint(f, (1 << 3) | 2)  # field 1, wire type 2
        self._write_varint(f, len(country_bytes))
        f.write(country_bytes)
        
        # CIDR 列表字段 (field 2)
        for start_ip, end_ip in ip_ranges:
            # 将 IP 范围转换为 CIDR
            try:
                start = ipaddress.ip_address(start_ip)
                end = ipaddress.ip_address(end_ip)
                
                # 生成 CIDR 表示
                if isinstance(start, ipaddress.IPv4Address):
                    # IPv4 CIDR
                    cidr = f"{start_ip}/{self._ipv4_to_prefixlen(start, end)}"
                else:
                    # IPv6 CIDR
                    cidr = f"{start_ip}/{self._ipv6_to_prefixlen(start, end)}"
                
                cidr_bytes = cidr.encode('utf-8')
                self._write_varint(f, (2 << 3) | 2)  # field 2, wire type 2
                self._write_varint(f, len(cidr_bytes))
                f.write(cidr_bytes)
            except ValueError as e:
                print(f"警告: 无效的 IP 范围 {start_ip}-{end_ip}: {e}")
                continue
    
    def _ipv4_to_prefixlen(self, start: ipaddress.IPv4Address, end: ipaddress.IPv4Address) -> int:
        """计算 IPv4 范围的网络前缀长度"""
        start_int = int(start)
        end_int = int(end)
        diff = end_int - start_int + 1
        
        # 找到最小的前缀长度
        prefixlen = 32
        while prefixlen > 0:
            if (1 << (32 - prefixlen)) >= diff:
                break
            prefixlen -= 1
        
        return prefixlen
    
    def _ipv6_to_prefixlen(self, start: ipaddress.IPv6Address, end: ipaddress.IPv6Address) -> int:
        """计算 IPv6 范围的网络前缀长度"""
        start_int = int(start)
        end_int = int(end)
        diff = end_int - start_int + 1
        
        # 找到最小的前缀长度
        prefixlen = 128
        while prefixlen > 0:
            if (1 << (128 - prefixlen)) >= diff:
                break
            prefixlen -= 1
        
        return prefixlen


def load_ip_ranges_from_file(file_path: str) -> List[Tuple[str, str]]:
    """从文件加载 IP 范围列表"""
    if not os.path.exists(file_path):
        return []
    
    ip_ranges = []
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # 支持多种格式：
            # 1. CIDR: 192.168.0.0/16
            # 2. 范围: 192.168.0.0-192.168.255.255
            # 3. 单个 IP: 192.168.0.1
            
            if '/' in line:
                # CIDR 格式
                try:
                    network = ipaddress.ip_network(line, strict=False)
                    ip_ranges.append((str(network.network_address), str(network.broadcast_address)))
                except ValueError:
                    continue
            elif '-' in line:
                # 范围格式
                parts = line.split('-', 1)
                if len(parts) == 2:
                    try:
                        start = ipaddress.ip_address(parts[0].strip())
                        end = ipaddress.ip_address(parts[1].strip())
                        ip_ranges.append((str(start), str(end)))
                    except ValueError:
                        continue
            else:
                # 单个 IP
                try:
                    ip = ipaddress.ip_address(line)
                    ip_ranges.append((str(ip), str(ip)))
                except ValueError:
                    continue
    
    return ip_ranges


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print("用法: python geoip_generator.py <IP范围文件> <国家代码> <输出文件>")
        print("或: python geoip_generator.py <数据目录> <输出文件>")
        sys.exit(1)
    
    if len(sys.argv) == 4:
        # 单个文件模式
        ip_file = sys.argv[1]
        country_code = sys.argv[2]
        output_path = sys.argv[3]
        
        ip_ranges = load_ip_ranges_from_file(ip_file)
        generator = GeoIPGenerator()
        generator.generate({country_code: ip_ranges}, output_path)
    else:
        # 目录模式（待实现）
        print("目录模式待实现")
        sys.exit(1)

