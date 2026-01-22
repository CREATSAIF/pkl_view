#!/bin/bash
# PKL文件查看器 - Linux/Mac一键启动脚本

cd "$(dirname "$0")"

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3，请先安装Python 3.8+"
    exit 1
fi

# 检查依赖是否安装
if ! python3 -c "import PyQt5" &> /dev/null; then
    echo "正在安装依赖..."
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "依赖安装失败，请手动运行: pip3 install -r requirements.txt"
        exit 1
    fi
fi

# 启动应用程序
echo "正在启动PKL文件查看器..."
python3 run.py "$@"