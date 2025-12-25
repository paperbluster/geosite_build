"""
geoip.dat 的 protobuf 定义
基于 v2ray-core 的 protobuf 定义
"""

from typing import List, Tuple, Dict
import struct
import ipaddress


class GeoIPEntry:
    """geoip 条目"""
    
    def __init__(self, country_code: str, ip_ranges: List[Tuple[str, str]]):
        """
        Args:
            country_code: 国家代码（如 'cn', 'us'）
            ip_ranges: IP 范围列表，每个元组为 (start_ip, end_ip)
        """
        self.country_code = country_code
        self.ip_ranges = ip_ranges
    
    def to_bytes(self) -> bytes:
        """转换为二进制格式"""
        # 简化的实现，实际应该使用 protobuf
        result = bytearray()
        
        # 写入国家代码
        country_bytes = self.country_code.encode('utf-8')
        result.extend(struct.pack('>I', len(country_bytes)))
        result.extend(country_bytes)
        
        # 写入 IP 范围数量
        result.extend(struct.pack('>I', len(self.ip_ranges)))
        
        # 写入每个 IP 范围
        for start_ip, end_ip in self.ip_ranges:
            # 判断是 IPv4 还是 IPv6
            start = ipaddress.ip_address(start_ip)
            end = ipaddress.ip_address(end_ip)
            
            if isinstance(start, ipaddress.IPv4Address):
                # IPv4: 4字节起始 + 4字节结束
                result.append(4)  # 版本标识
                result.extend(start.packed)
                result.extend(end.packed)
            else:
                # IPv6: 16字节起始 + 16字节结束
                result.append(6)  # 版本标识
                result.extend(start.packed)
                result.extend(end.packed)
        
        return bytes(result)


def generate_geoip_dat(entries: Dict[str, List[Tuple[str, str]]], output_path: str):
    """
    生成 geoip.dat 文件
    
    Args:
        entries: 字典，键为类别名（如 'cn', 'us'），值为 IP 范围列表
        output_path: 输出文件路径
    """
    # 注意：这是简化实现
    # 实际的 geoip.dat 格式更复杂，需要完整的 protobuf 序列化
    # 建议使用 v2ray-core 的 protobuf 定义文件
    
    with open(output_path, 'wb') as f:
        # 写入文件头（magic number）
        f.write(b'V2RAY\x00\x00')
        
        # 写入条目数量
        f.write(struct.pack('>I', len(entries)))
        
        # 写入每个条目
        for country_code, ip_ranges in entries.items():
            entry = GeoIPEntry(country_code, ip_ranges)
            entry_bytes = entry.to_bytes()
            f.write(struct.pack('>I', len(entry_bytes)))
            f.write(entry_bytes)
    
    print(f"已生成 geoip.dat: {output_path}")

