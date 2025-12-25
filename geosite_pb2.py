"""
geosite.dat 的 protobuf 定义
基于 v2ray-core 的 protobuf 定义
"""

# 注意：这个文件需要根据实际的 protobuf 定义生成
# 可以使用 protoc 从 .proto 文件生成，或者手动实现

from typing import List, Dict
import struct


class GeoSiteEntry:
    """geosite 条目"""
    
    def __init__(self, country_code: str, domains: List[str]):
        self.country_code = country_code
        self.domains = domains
    
    def to_bytes(self) -> bytes:
        """转换为二进制格式"""
        # 简化的实现，实际应该使用 protobuf
        # 格式：country_code长度(4字节) + country_code + 域名数量(4字节) + 域名列表
        result = bytearray()
        
        # 写入国家代码
        country_bytes = self.country_code.encode('utf-8')
        result.extend(struct.pack('>I', len(country_bytes)))
        result.extend(country_bytes)
        
        # 写入域名数量
        result.extend(struct.pack('>I', len(self.domains)))
        
        # 写入每个域名
        for domain in self.domains:
            domain_bytes = domain.encode('utf-8')
            result.extend(struct.pack('>I', len(domain_bytes)))
            result.extend(domain_bytes)
        
        return bytes(result)


def generate_geosite_dat(entries: Dict[str, List[str]], output_path: str):
    """
    生成 geosite.dat 文件
    
    Args:
        entries: 字典，键为类别名（如 'cn', 'geolocation-!cn'），值为域名列表
        output_path: 输出文件路径
    """
    # 注意：这是简化实现
    # 实际的 geosite.dat 格式更复杂，需要完整的 protobuf 序列化
    # 建议使用 v2ray-core 的 protobuf 定义文件
    
    with open(output_path, 'wb') as f:
        # 写入文件头（magic number）
        f.write(b'V2RAY\x00\x00')
        
        # 写入条目数量
        f.write(struct.pack('>I', len(entries)))
        
        # 写入每个条目
        for country_code, domains in entries.items():
            entry = GeoSiteEntry(country_code, domains)
            entry_bytes = entry.to_bytes()
            f.write(struct.pack('>I', len(entry_bytes)))
            f.write(entry_bytes)
    
    print(f"已生成 geosite.dat: {output_path}")

