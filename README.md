# 电话自动输入工具

自动化电话号码输入工具，支持 Android 模拟器（雷电、夜神、MuMu 等）。

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置

编辑 `config/config.json`，设置图片路径和偏移量。

### 3. 准备电话列表

创建 `phones.txt` 文件，每行一个电话号码。

### 4. 运行

```bash
python main.py
```

## 功能特点

- ✅ 图像识别定位
- ✅ 自动输入电话号码
- ✅ 支持 Android 模拟器
- ✅ 使用 PyDirectInput 提高可靠性
- ✅ 支持批量处理

## 依赖

- PyDirectInput - 输入控制
- PyScreeze - 图像识别
- opencv-python - 图像处理
- pyperclip - 剪贴板操作

## 许可证

MIT License
