# 域名过滤功能说明

## 功能说明

为了解决某些外国域名虽然解析到中国IP但实际无法访问的问题，本工具提供了域名过滤功能。

**工作原理**：
- 从直连域名列表中识别并移除那些"必须走代理"的域名
- 将这些域名移动到代理列表，确保它们走代理访问

## 配置文件

### 1. force-proxy-domains.txt

**作用**：维护必须走代理的域名黑名单

**格式**：
- 每行一个域名
- 支持通配符模式（如 `*.google.com`）
- 以 `#` 开头的行为注释
- 支持精确匹配和子域名匹配

**示例**：
```
# Google 服务
fonts.gstatic.com
ajax.googleapis.com
*.google.com
*.googleapis.com
```

**匹配规则**：
- `fonts.gstatic.com` - 精确匹配
- `*.google.com` - 匹配所有 `.google.com` 的子域名（如 `www.google.com`、`mail.google.com`）
- `google.com` - 匹配 `google.com` 及其所有子域名

### 2. force-proxy-patterns.txt

**作用**：使用正则表达式匹配域名模式

**格式**：
- 每行一个正则表达式
- 以 `#` 开头的行为注释
- 使用 Python 正则表达式语法

**示例**：
```
# Google 系列
^.*\.google\.com$
^.*\.googleapis\.com$
^.*\.youtube\.com$
```

**常用模式**：
- `^.*\.google\.com$` - 匹配所有 `.google.com` 域名
- `^github\.com$` - 精确匹配 `github.com`
- `^.*\.github\.io$` - 匹配所有 `.github.io` 域名

## 使用方式

1. **编辑黑名单文件**：
   - 打开 `force-proxy-domains.txt` 或 `force-proxy-patterns.txt`
   - 添加需要过滤的域名或模式
   - 保存文件

2. **运行生成脚本**：
   ```bash
   python build.py
   ```
   或
   ```bash
   build.bat
   ```

3. **查看过滤结果**：
   脚本会显示过滤统计信息，例如：
   ```
   正在过滤必须走代理的域名...
     加载了 15 个黑名单域名和 20 个匹配模式
     从直连列表中移除了 123 个域名到代理列表
     移除的域名示例: fonts.gstatic.com, ajax.googleapis.com, ...
   ```

## 维护建议

### 常见需要过滤的服务

1. **Google 系列**：
   - `*.google.com`
   - `*.googleapis.com`
   - `*.gstatic.com`
   - `*.youtube.com`
   - `*.googlevideo.com`

2. **GitHub 系列**：
   - `github.com`
   - `*.github.io`
   - `*.githubusercontent.com`

3. **Telegram**：
   - `*.telegram.org`
   - `*.t.me`

4. **Facebook**：
   - `*.facebook.com`
   - `*.fbcdn.net`

5. **Twitter**：
   - `*.twitter.com`
   - `*.twimg.com`

6. **其他**：
   - `*.reddit.com`
   - `*.pikpak.com`
   - 等等...

### 如何发现需要过滤的域名

1. **实际测试**：
   - 访问域名，如果无法访问但解析到中国IP，则需要过滤

2. **查看日志**：
   - 在 V2Ray 日志中查看哪些域名被错误地直连了

3. **社区反馈**：
   - 参考其他用户的经验

## 注意事项

1. **过滤顺序**：
   - 过滤在去重和移除冗余之前执行
   - 确保过滤后的域名不会再次被处理

2. **性能影响**：
   - 过滤操作很快，不会显著影响生成速度
   - 建议使用 `force-proxy-domains.txt`（简单快速）
   - 复杂匹配使用 `force-proxy-patterns.txt`（正则表达式）

3. **误过滤**：
   - 如果某个域名被误过滤，可以从黑名单中移除
   - 或者使用 `direct.txt` 文件强制添加到直连列表

## 示例配置

### force-proxy-domains.txt 完整示例

```
# 必须走代理的域名黑名单
# 这些域名即使解析到中国IP，也应该走代理

# Google 服务
fonts.gstatic.com
ajax.googleapis.com
www.google.com
*.google.com
*.googleapis.com
*.gstatic.com
*.googleusercontent.com
*.googlevideo.com

# YouTube
*.youtube.com
*.youtu.be
*.ytimg.com

# GitHub
github.com
*.github.io
*.githubusercontent.com

# Telegram
*.telegram.org
*.t.me

# Facebook
*.facebook.com
*.fbcdn.net

# Twitter
*.twitter.com
*.twimg.com

# Reddit
*.reddit.com

# PikPak
*.pikpak.com
```

### force-proxy-patterns.txt 完整示例

```
# 必须走代理的域名模式（正则表达式）

# Google 系列
^.*\.google\.com$
^.*\.googleapis\.com$
^.*\.gstatic\.com$
^.*\.googleusercontent\.com$
^.*\.googlevideo\.com$
^.*\.youtube\.com$
^.*\.youtu\.be$

# GitHub 系列
^github\.com$
^.*\.github\.io$
^.*\.githubusercontent\.com$

# Telegram
^.*\.telegram\.org$
^.*\.t\.me$

# Facebook
^.*\.facebook\.com$
^.*\.fbcdn\.net$

# Twitter
^.*\.twitter\.com$
^.*\.twimg\.com$

# Reddit
^.*\.reddit\.com$

# PikPak
^.*\.pikpak\.com$
```

