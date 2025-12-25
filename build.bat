@echo off
setlocal enabledelayedexpansion
chcp 65001
title V2Ray 规则文件生成器

echo.
echo ========================================
echo      V2Ray 规则文件生成器 (Python 3.13)
echo ========================================
echo.

REM 设置颜色
color 0A

REM 设置项目目录
set "PROJECT_DIR=%~dp0"
cd /d "!PROJECT_DIR!"

echo 🚀 开始环境检测和启动...
echo.

REM 检查Python环境
echo [1/5] 检查Python环境...
set "PYTHON_EXE="
set "PYTHON_EMBEDDED_DIR=!PROJECT_DIR!python_embedded"

REM 首先检查系统是否有Python
python --version >nul 2>&1
if errorlevel 1 goto :check_embedded
set "PYTHON_EXE=python"
goto :python_found

:check_embedded
echo ⚠️  系统未安装Python，检查本地Python Embedded...

REM 检查本地是否已有Python Embedded
if exist "!PYTHON_EMBEDDED_DIR!\python.exe" (
    echo ✅ 找到本地Python Embedded
    set "PYTHON_EXE=!PYTHON_EMBEDDED_DIR!\python.exe"
    goto :python_found
) else (
    echo ⚠️  本地未找到Python Embedded，开始自动下载部署...
    echo.
    
    REM 创建临时下载目录
    set "TEMP_DOWNLOAD=!PROJECT_DIR!temp_python_download"
    if not exist "!TEMP_DOWNLOAD!" mkdir "!TEMP_DOWNLOAD!"
    
    REM 检测系统架构
    if "%PROCESSOR_ARCHITECTURE%"=="AMD64" (
        set "PYTHON_VERSION=3.13.0"
        set "PYTHON_ARCH=64"
        set "PYTHON_URL=https://www.python.org/ftp/python/!PYTHON_VERSION!/python-!PYTHON_VERSION!-embed-amd64.zip"
        set "PYTHON_ZIP=!TEMP_DOWNLOAD!\python-embedded.zip"
    ) else (
        set "PYTHON_VERSION=3.13.0"
        set "PYTHON_ARCH=32"
        set "PYTHON_URL=https://www.python.org/ftp/python/!PYTHON_VERSION!/python-!PYTHON_VERSION!-embed-win32.zip"
        set "PYTHON_ZIP=!TEMP_DOWNLOAD!\python-embedded.zip"
    )
    
    echo 正在下载Python Embedded !PYTHON_VERSION! ^(!PYTHON_ARCH!位^)...
    echo 这可能需要几分钟，请耐心等待...
    echo.
    
    REM 使用PowerShell下载Python Embedded
    echo 正在下载: !PYTHON_URL!
    powershell -Command "& {[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; $ProgressPreference = 'SilentlyContinue'; Invoke-WebRequest -Uri '!PYTHON_URL!' -OutFile '!PYTHON_ZIP!' -UseBasicParsing}"
    
    if not exist "!PYTHON_ZIP!" (
        echo ❌ Python Embedded下载失败
        echo 可能的原因：
        echo • 网络连接问题
        echo • 下载服务器不可用
        echo.
        echo 请检查网络连接后重试，或手动下载Python并安装
        echo 下载地址：https://www.python.org/downloads/
        pause
        exit /b 1
    )
    
    echo ✅ 下载完成，正在解压部署...
    
    REM 创建Python Embedded目录
    if not exist "!PYTHON_EMBEDDED_DIR!" mkdir "!PYTHON_EMBEDDED_DIR!"
    
    REM 使用PowerShell解压
    powershell -Command "Expand-Archive -Path '!PYTHON_ZIP!' -DestinationPath '!PYTHON_EMBEDDED_DIR!' -Force"
    
    REM 清理临时文件
    if exist "!TEMP_DOWNLOAD!" rmdir /s /q "!TEMP_DOWNLOAD!"
    
    REM 检查解压是否成功
    if not exist "!PYTHON_EMBEDDED_DIR!\python.exe" (
        echo ❌ Python Embedded解压失败
        pause
        exit /b 1
    )
    
    REM 配置Python Embedded的路径
    set "PYTHON_EXE=!PYTHON_EMBEDDED_DIR!\python.exe"
    
    REM 修改python313._pth文件以启用site-packages
    if exist "!PYTHON_EMBEDDED_DIR!\python313._pth" (
        REM 备份原文件
        copy "!PYTHON_EMBEDDED_DIR!\python313._pth" "!PYTHON_EMBEDDED_DIR!\python313._pth.bak" >nul
        REM 读取并修改文件，取消注释import site
        powershell -Command "(Get-Content '!PYTHON_EMBEDDED_DIR!\python313._pth') -replace '#import site', 'import site' | Set-Content '!PYTHON_EMBEDDED_DIR!\python313._pth'"
    )
    
    echo ✅ Python Embedded部署完成
    echo.
    echo 正在为Python Embedded安装pip...
    
    REM 下载并安装pip
    set "GET_PIP_URL=https://bootstrap.pypa.io/get-pip.py"
    set "GET_PIP_SCRIPT=!PYTHON_EMBEDDED_DIR!\get-pip.py"
    
    powershell -Command "& {[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; $ProgressPreference = 'SilentlyContinue'; Invoke-WebRequest -Uri '!GET_PIP_URL!' -OutFile '!GET_PIP_SCRIPT!' -UseBasicParsing}"
    
    if exist "!GET_PIP_SCRIPT!" (
        "!PYTHON_EXE!" "!GET_PIP_SCRIPT!" --quiet
        if errorlevel 1 (
            echo ⚠️  pip安装失败，尝试使用ensurepip...
            "!PYTHON_EXE!" -m ensurepip --upgrade --default-pip
        )
        del "!GET_PIP_SCRIPT!" >nul 2>&1
        echo ✅ pip安装完成
    ) else (
        echo ⚠️  无法下载get-pip.py，尝试使用ensurepip...
        "!PYTHON_EXE!" -m ensurepip --upgrade --default-pip
        if errorlevel 1 (
            echo ❌ pip安装失败
            pause
            exit /b 1
        ) else (
            echo ✅ pip安装完成
        )
    )

    goto :python_found
)

:python_found
REM 验证Python是否可用
"!PYTHON_EXE!" --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python环境验证失败
    pause
    exit /b 1
)

"!PYTHON_EXE!" --version
echo ✅ Python环境正常

REM 检查依赖包
echo.
echo [2/5] 检查依赖包...
"!PYTHON_EXE!" -c "import requests" >nul 2>&1
if errorlevel 1 (
    echo ⚠️  检测到缺少依赖包，正在自动安装...
    echo 这可能需要几分钟，请耐心等待...
    "!PYTHON_EXE!" -m pip install --upgrade pip -i https://pypi.org/simple
    "!PYTHON_EXE!" -m pip install -r requirements.txt -i https://pypi.org/simple
    if errorlevel 1 (
        echo ❌ 依赖包安装失败
        echo 请检查网络连接或手动安装：
        echo "!PYTHON_EXE!" -m pip install -r requirements.txt -i https://pypi.org/simple
        pause
        exit /b 1
    )
    echo ✅ 依赖包安装完成
) else (
    REM 检查其他依赖
    "!PYTHON_EXE!" -c "import google.protobuf" >nul 2>&1
    if errorlevel 1 (
        echo ⚠️  检测到缺少依赖包，正在自动安装...
        "!PYTHON_EXE!" -m pip install --upgrade pip -i https://pypi.org/simple
        "!PYTHON_EXE!" -m pip install -r requirements.txt -i https://pypi.org/simple
        if errorlevel 1 (
            echo ❌ 依赖包安装失败
            pause
            exit /b 1
        )
        echo ✅ 依赖包安装完成
    ) else (
        echo ✅ 依赖包已安装
    )
)

REM 启动生成脚本
echo.
echo [3/5] 开始生成V2Ray规则文件...
echo.
"!PYTHON_EXE!" build.py

if errorlevel 1 (
    echo.
    echo ❌ 生成失败
    echo 请检查错误信息并重试
    pause
    exit /b 1
)

echo.
echo ✅ 生成完成！文件保存在 publish 目录中
echo.
pause
