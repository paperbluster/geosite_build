"""
geosite.dat 生成器
完全按照 domain-list-community 的实现方式生成 geosite.dat 文件
参考 v2ray-core 的 routercommon.proto 定义
"""

import os
import re
from typing import List, Dict, Optional
from pathlib import Path


class GeoSiteGenerator:
    """geosite.dat 文件生成器 - 完全按照 domain-list-community 的实现"""
    
    # 根据 domain-list-community/main.go 的实现：
    # 1. 使用 router.GeoSiteList protobuf 结构
    # 2. 直接使用 proto.Marshal() 序列化，没有文件头
    # 3. GeoSiteList { repeated GeoSite entry = 1; }
    # 4. GeoSite { string country_code = 1; repeated Domain domain = 2; }
    # 5. Domain { DomainType type = 1; string value = 2; repeated Domain_Attribute attribute = 3; }
    
    # DomainType 枚举值（根据 routercommon.proto 和 domain-list-community/main.go）
    # 注意：protobuf 定义中：
    #   Plain = 0, Regex = 1, RootDomain = 2, Full = 3
    # 但 domain-list-community 的映射是：
    #   domain: -> RootDomain (2)
    #   regexp: -> Regex (1)
    #   keyword: -> Plain (0)
    #   full: -> Full (3)
    DOMAIN_TYPE_PLAIN = 0         # keyword: 类型 -> Domain_Plain
    DOMAIN_TYPE_REGEX = 1         # regexp: 类型 -> Domain_Regex
    DOMAIN_TYPE_ROOT_DOMAIN = 2   # domain: 类型 -> Domain_RootDomain
    DOMAIN_TYPE_FULL = 3          # full: 类型 -> Domain_Full
    
    def __init__(self):
        pass  # 没有文件头
    
    def generate(self, entries: Dict[str, List[str]], output_path: str):
        """
        生成 geosite.dat 文件
        
        Args:
            entries: 字典，键为类别名（如 'cn', 'geolocation-!cn'），值为域名列表
            output_path: 输出文件路径
        """
        # 对条目按 country_code 排序（与 Go 代码一致）
        sorted_entries = sorted(entries.items(), key=lambda x: x[0].lower())
        
        # 序列化 GeoSiteList
        geosite_list_data = self._serialize_geosite_list(sorted_entries)
        
        with open(output_path, 'wb') as f:
            # 直接写入 protobuf 序列化数据，没有文件头！
            f.write(geosite_list_data)
        
        print(f"已生成 geosite.dat: {output_path} ({os.path.getsize(output_path)} bytes)")
    
    def _serialize_geosite_list(self, entries: List[tuple]) -> bytes:
        """序列化 GeoSiteList"""
        result = bytearray()
        
        # field 1: repeated GeoSite entry
        for country_code, domains in entries:
            if not domains:
                continue
            # 序列化 GeoSite entry
            entry_data = self._serialize_geosite(country_code, domains)
            self._write_field_bytes(result, 1, 2, entry_data)
        
        return bytes(result)
    
    def _serialize_geosite(self, country_code: str, domains: List[str]) -> bytes:
        """序列化一个 GeoSite"""
        result = bytearray()
        
        # field 1: string country_code
        country_bytes = country_code.encode('utf-8')
        self._write_field_bytes(result, 1, 2, country_bytes)
        
        # field 2: repeated Domain domain
        for domain in domains:
            domain_data = self._serialize_domain(domain)
            if domain_data:
                self._write_field_bytes(result, 2, 2, domain_data)
        
        return bytes(result)
    
    def _serialize_domain(self, domain: str) -> Optional[bytes]:
        """序列化一个 Domain 对象"""
        result = bytearray()
        
        # 跳过空域名
        if not domain or not domain.strip():
            return None
        
        # 解析域名类型和值（按照 domain-list-community 的 parseDomain 逻辑）
        domain_type = self.DOMAIN_TYPE_ROOT_DOMAIN
        domain_value = domain.strip()
        
        # 跳过 include: 指令（应该在处理阶段已经展开）
        if domain_value.startswith('include:'):
            return None
        
        # 处理不同类型的规则
        if domain_value.startswith('full:'):
            domain_type = self.DOMAIN_TYPE_FULL
            domain_value = domain_value[5:].strip()  # 去掉 'full:' 前缀
        elif domain_value.startswith('regexp:'):
            domain_type = self.DOMAIN_TYPE_REGEX
            domain_value = domain_value[7:].strip()  # 去掉 'regexp:' 前缀（不转小写）
        elif domain_value.startswith('keyword:'):
            domain_type = self.DOMAIN_TYPE_PLAIN
            domain_value = domain_value[8:].strip().lower()  # 去掉 'keyword:' 前缀，转小写
        elif domain_value.startswith('domain:'):
            domain_type = self.DOMAIN_TYPE_ROOT_DOMAIN
            domain_value = domain_value[7:].strip().lower()  # 去掉 'domain:' 前缀，转小写
        else:
            # 普通域名（默认 domain 类型，转小写）
            domain_type = self.DOMAIN_TYPE_ROOT_DOMAIN
            domain_value = domain_value.lower()
        
        # 验证域名值不为空
        if not domain_value:
            return None
        
        # 对于非正则表达式类型，验证基本格式（避免明显的无效字符）
        if domain_type != self.DOMAIN_TYPE_REGEX:
            # 检查是否包含明显的无效字符（但允许通配符等）
            if '\x00' in domain_value or len(domain_value) > 255:
                return None
        
        # field 1: DomainType type (varint, wire_type=0)
        self._write_field_varint(result, 1, 0, domain_type)
        
        # field 2: string value (length-delimited, wire_type=2)
        value_bytes = domain_value.encode('utf-8')
        self._write_field_bytes(result, 2, 2, value_bytes)
        
        # field 3: repeated Domain_Attribute attribute (暂时不处理属性)
        # 如果需要支持属性（如 @cn），可以在这里添加
        
        return bytes(result)
    
    def _write_field_bytes(self, result: bytearray, field_number: int, wire_type: int, data: bytes):
        """写入 protobuf 字段（length-delimited，wire_type=2）到字节数组"""
        tag = (field_number << 3) | wire_type
        self._write_varint_bytes(result, tag)
        self._write_varint_bytes(result, len(data))
        result.extend(data)
    
    def _write_field_varint(self, result: bytearray, field_number: int, wire_type: int, value: int):
        """写入 protobuf 字段（varint，wire_type=0）到字节数组"""
        tag = (field_number << 3) | wire_type
        self._write_varint_bytes(result, tag)
        self._write_varint_bytes(result, value)
    
    def _write_varint_bytes(self, result: bytearray, value: int):
        """写入变长整数（protobuf varint 格式）到字节数组"""
        # 对于非负数，直接编码
        # 对于负数，使用 zigzag 编码（但这里应该不会有负数）
        if value < 0:
            value = (value << 1) ^ (value >> 31)
        
        while value > 0x7F:
            result.append((value & 0x7F) | 0x80)
            value >>= 7
        result.append(value & 0x7F)


def load_domain_list_from_file(file_path: str) -> List[str]:
    """从文件加载域名列表（按照 domain-list-community 的格式）"""
    if not os.path.exists(file_path):
        return []
    
    domains = []
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            line = line.strip()
            # 移除注释（# 之后的内容）
            if '#' in line:
                line = line[:line.index('#')].strip()
            if not line:
                continue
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
