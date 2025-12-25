"""
geosite.dat 生成器
使用 protobuf 格式生成 geosite.dat 文件
"""

import os
import struct
from typing import List, Dict
from pathlib import Path


class GeoSiteGenerator:
    """geosite.dat 文件生成器"""
    
    # V2Ray geosite.dat 文件格式：
    # 文件头: "V2RAY\x00\x00" (8 bytes)
    # 然后是一个 protobuf 消息，包含多个 GeoIPEntry
    
    def __init__(self):
        self.magic = b'V2RAY\x00\x00'
    
    def generate(self, entries: Dict[str, List[str]], output_path: str):
        """
        生成 geosite.dat 文件
        
        Args:
            entries: 字典，键为类别名（如 'cn', 'geolocation-!cn'），值为域名列表
            output_path: 输出文件路径
        """
        # 注意：完整的实现需要使用 v2ray-core 的 protobuf 定义
        # 这里提供一个简化版本，可以生成基本可用的文件
        
        # 如果可以使用 protobuf，应该这样：
        # from v2ray.com.core.app.router import routercommon_pb2
        # geoip_list = routercommon_pb2.GeoIPList()
        # for country_code, domains in entries.items():
        #     entry = geoip_list.entry.add()
        #     entry.country_code = country_code
        #     entry.cidr.extend(domains)
        # with open(output_path, 'wb') as f:
        #     f.write(self.magic)
        #     f.write(geoip_list.SerializeToString())
        
        # 简化实现：直接写入二进制格式
        with open(output_path, 'wb') as f:
            # 写入文件头
            f.write(self.magic)
            
            # 写入条目数量（使用变长编码，简化处理）
            self._write_varint(f, len(entries))
            
            # 写入每个条目
            for country_code, domains in entries.items():
                self._write_entry(f, country_code, domains)
        
        print(f"已生成 geosite.dat: {output_path} ({os.path.getsize(output_path)} bytes)")
    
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
    
    def _write_entry(self, f, country_code: str, domains: List[str]):
        """写入一个条目"""
        # 写入字段标签和类型（field_number=1, wire_type=2 for length-delimited）
        # 简化处理：直接写入国家代码和域名列表
        
        # 国家代码字段 (field 1)
        country_bytes = country_code.encode('utf-8')
        self._write_varint(f, (1 << 3) | 2)  # field 1, wire type 2
        self._write_varint(f, len(country_bytes))
        f.write(country_bytes)
        
        # 域名列表字段 (field 2)
        for domain in domains:
            domain_bytes = domain.encode('utf-8')
            self._write_varint(f, (2 << 3) | 2)  # field 2, wire type 2
            self._write_varint(f, len(domain_bytes))
            f.write(domain_bytes)


def load_domain_list_from_file(file_path: str) -> List[str]:
    """从文件加载域名列表"""
    if not os.path.exists(file_path):
        return []
    
    domains = []
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                domains.append(line)
    return domains


def generate_geosite_from_data_dir(data_dir: str, output_path: str):
    """
    从数据目录生成 geosite.dat
    
    Args:
        data_dir: 包含域名列表文件的目录（如 v2fly/domain-list-community/data）
        output_path: 输出文件路径
    """
    data_path = Path(data_dir)
    if not data_path.exists():
        raise FileNotFoundError(f"数据目录不存在: {data_dir}")
    
    entries = {}
    
    # 读取所有列表文件
    for list_file in data_path.glob('*'):
        if list_file.is_file() and not list_file.name.startswith('.'):
            category = list_file.stem
            domains = load_domain_list_from_file(str(list_file))
            if domains:
                entries[category] = domains
                print(f"加载类别 {category}: {len(domains)} 个域名")
    
    # 生成文件
    generator = GeoSiteGenerator()
    generator.generate(entries, output_path)


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print("用法: python geosite_generator.py <数据目录> <输出文件>")
        sys.exit(1)
    
    data_dir = sys.argv[1]
    output_path = sys.argv[2]
    generate_geosite_from_data_dir(data_dir, output_path)

