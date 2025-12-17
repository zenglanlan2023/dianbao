#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
电话自动输入工具 - 主入口文件
Phone Auto Input Tool - Main Entry Point

这个工具从文本文件读取电话号码列表，通过图像识别在桌面应用中自动输入电话号码。
This tool reads phone numbers from a text file and automatically inputs them 
into desktop applications using image recognition.
"""

import sys
import tkinter as tk
from pathlib import Path

from src.main_window import MainWindow
from src.config_loader import load_config


def main():
    """
    主函数 - 启动应用程序
    Main function - Start the application
    """
    print("电话自动输入工具 v1.0")
    print("Phone Auto Input Tool v1.0")
    print("-" * 50)
    
    # 加载配置 / Load configuration
    config = load_config()
    print(f"✓ 配置加载成功 / Configuration loaded successfully")
    
    # 初始化GUI / Initialize GUI
    print("✓ 启动图形界面 / Starting GUI")
    root = tk.Tk()
    app = MainWindow(root, config)
    app.run()


if __name__ == "__main__":
    main()
