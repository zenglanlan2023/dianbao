#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, shutil, subprocess
from pathlib import Path

print("打包中...")

# 清理
for d in ["build", "dist", "release_package"]:
    if os.path.exists(d):
        try:
            shutil.rmtree(d)
        except PermissionError:
            print(f"⚠ 跳过 {d} (文件被占用)")
for f in ["main.spec", "电话自动输入工具.spec"]:
    if os.path.exists(f):
        try:
            os.remove(f)
        except PermissionError:
            print(f"⚠ 跳过 {f} (文件被占用)")

# 打包
subprocess.run([
    "pyinstaller", "--onefile", "--windowed",
    "--name=电话自动输入工具",
    "--add-data=config;config",
    "--add-data=images;images",
    "--add-data=src;src",
    "--clean", "--noconfirm", "main.py"
], check=True)

# 创建发布包
release = Path("release_package")
release.mkdir()
shutil.copy("dist/电话自动输入工具.exe", release)
shutil.copytree("config", release / "config")
shutil.copytree("images", release / "images")
shutil.copy("phones.txt", release)

# 创建说明
with open(release / "使用说明.txt", "w", encoding="utf-8") as f:
    f.write("""电话自动输入工具 v2.0

使用方法：
1. 准备电话列表文件（每行一个号码）
2. 双击运行 exe
3. 选择电话列表文件
4. 点击"开始自动化"

配置文件：config/config.json
图片文件：images/*.png
""")

# 清理
try:
    shutil.rmtree("build")
except: pass
for f in ["main.spec", "电话自动输入工具.spec"]:
    try:
        if os.path.exists(f): os.remove(f)
    except: pass

print(f"✓ 完成！发布包：{release.absolute()}")
