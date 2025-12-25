# V2Ray 规则文件生成器 (Python 3.13)

使用 Python 3.13 重写的 V2Ray 规则文件生成工具，可以生成 `geoip.dat` 和 `geosite.dat` 文件。

## 功能特性

- 自动收集多个数据源的域名和 IP 信息
- 支持域名去重和冗余处理
- 生成符合 V2Ray 格式的 `geosite.dat` 文件
- 下载或生成 `geoip.dat` 文件
- 生成文本格式的域名列表文件

## 安装依赖

```bash
# 使用 pypi 代理源安装
pip install -i https://pypi.org/simple -r requirements.txt
```

## 使用方法

### 基本使用

```bash
python build.py
```

脚本会自动：
1. 下载所有需要的数据源
2. 处理域名列表（去重、移除冗余）
3. 生成 `geosite.dat` 文件
4. 下载 `geoip.dat` 文件
5. 生成文本列表文件
6. 生成 SHA256 校验文件

所有生成的文件会保存在 `publish` 目录中。

### 高级使用

#### 使用本地 GFWList 文件

如果你有转换好的 GFWList 文件，可以将其命名为 `gfwlist.txt` 放在项目根目录，脚本会自动使用。

#### 使用自定义域名列表

可以在项目根目录创建以下文件来自定义域名：
- `direct.txt` - 自定义直连域名
- `proxy.txt` - 自定义代理域名
- `reject.txt` - 自定义广告域名

#### 移除不需要的域名

可以创建以下文件来移除域名：
- `direct-need-to-remove.txt` - 需要移除的直连域名
- `proxy-need-to-remove.txt` - 需要移除的代理域名
- `reject-need-to-remove.txt` - 需要移除的广告域名

## 生成的文件

- `geoip.dat` - V2Ray IP 地理位置数据库
- `geosite.dat` - V2Ray 域名分类数据库
- `direct-list.txt` - 直连域名列表
- `proxy-list.txt` - 代理域名列表
- `reject-list.txt` - 广告域名列表
- `win-spy.txt` - Windows 隐私跟踪域名
- `win-update.txt` - Windows 更新域名
- `win-extra.txt` - Windows 额外跟踪域名
- `*.sha256sum` - 文件校验和

## 数据源

脚本会从以下数据源收集信息：

- **域名列表**:
  - felixonmars/dnsmasq-china-list - 中国大陆域名
  - v2fly/domain-list-community - V2Ray 官方域名列表
  - Loyalsoldier/domain-list-custom - 自定义域名列表
  - gfwlist/gfwlist - GFWList

- **广告域名**:
  - AdblockPlus EasyList
  - AdGuard DNS Filter
  - Peter Lowe's Adservers
  - Dan Pollock's hosts

- **Windows 域名**:
  - crazy-max/WindowsSpyBlocker

- **IP 数据**:
  - Loyalsoldier/geoip - GeoIP 数据库

## 注意事项

1. **protobuf 格式**: 当前实现使用简化的 protobuf 格式。如果需要完全兼容 V2Ray 的格式，建议使用 v2ray-core 的官方 protobuf 定义文件。

2. **GFWList 转换**: GFWList 需要先转换为域名列表。你可以使用 `gfwlist2dnsmasq` 工具转换，或者提供已转换的 `gfwlist.txt` 文件。

3. **网络连接**: 脚本需要访问 GitHub 和其他数据源，请确保网络连接正常。

4. **数据更新**: 建议定期运行脚本以获取最新的规则数据。

## 开发说明

### 项目结构

```
.
├── build.py                 # 主生成脚本
├── geosite_generator.py     # geosite.dat 生成器
├── geoip_generator.py       # geoip.dat 生成器
├── geosite_pb2.py          # geosite protobuf 定义（简化版）
├── geoip_pb2.py            # geoip protobuf 定义（简化版）
├── requirements.txt        # Python 依赖
└── publish/                # 输出目录
```

### 扩展功能

如果需要添加新的数据源或处理逻辑，可以修改 `build.py` 中的 `DataCollector` 和 `DomainProcessor` 类。

## 许可证

本项目遵循原项目的许可证。

