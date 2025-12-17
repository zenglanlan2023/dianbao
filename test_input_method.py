#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试不同的输入方法"""

import time
import pydirectinput

print("5秒后开始测试...")
time.sleep(5)

print("\n=== 测试1: 直接输入数字（逐个字符）===")
for char in "1234567890":
    pydirectinput.press(char)
    time.sleep(0.1)

time.sleep(2)

print("\n=== 测试2: 测试回退键 ===")
for _ in range(5):
    pydirectinput.press('backspace')
    time.sleep(0.2)

time.sleep(2)

print("\n=== 测试3: 使用剪贴板粘贴 ===")
import pyperclip
pyperclip.copy("9876543210")
time.sleep(0.1)

pydirectinput.keyDown('ctrl')
time.sleep(0.05)
pydirectinput.press('v')
time.sleep(0.05)
pydirectinput.keyUp('ctrl')

print("\n测试完成！")
