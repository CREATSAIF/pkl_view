#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
PKL文件查看器 - 一键启动脚本
"""

import sys
import os

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 启动应用程序
from pkl_viewer.main import main

if __name__ == '__main__':
    main()