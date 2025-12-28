#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主窗口模块
Main Window Module

提供图形用户界面，包含文件选择、控制按钮和日志显示
Provides graphical user interface with file selection, control buttons, and log display
"""

import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext
from typing import Optional, List, Callable
from datetime import datetime
import threading
from pathlib import Path
import queue

from src.phone_list_loader import PhoneListLoader
from src.automation_controller import AutomationController
from src.image_recognizer import ImageRecognizer
from src.automation_executor import AutomationExecutor


class MainWindow:
    """
    主窗口类
    Main Window Class
    
    管理GUI界面和用户交互
    Manages GUI interface and user interactions
    """
    
    def __init__(self, root: tk.Tk, config: Optional[dict] = None):
        """
        初始化主窗口
        Initialize main window
        
        Args:
            root: Tkinter根窗口 / Tkinter root window
            config: 配置字典，如果不提供则使用默认配置 / Configuration dictionary, uses defaults if not provided
        """
        self.root = root
        self.root.title("电话自动输入工具 / Phone Auto Input Tool")
        self.root.geometry("800x600")
        
        # 数据成员 / Data members
        self.phone_loader = PhoneListLoader()
        self.phone_list: List[str] = []
        self.selected_file_path: Optional[str] = None
        self.automation_thread: Optional[threading.Thread] = None
        self.automation_controller: Optional[AutomationController] = None
        self.is_running = False
        
        # 上次文件路径配置文件 / Last file path config file
        self.last_file_path_config = Path("config/last_file.txt")
        
        # 线程安全的日志队列 / Thread-safe log queue
        self.log_queue: queue.Queue = queue.Queue()
        
        # 保存配置 / Save configuration
        if config is None:
            from src.config_loader import ConfigLoader
            self.config = ConfigLoader.get_default_config()
        else:
            self.config = config
        
        # 创建界面组件 / Create UI components
        self.create_widgets()
        
        # 启动日志处理 / Start log processing
        self._process_log_queue()
        
        # 设置窗口关闭处理 / Set window close handler
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # 加载上次选择的文件 / Load last selected file
        self.load_last_file()
        
        # 加载保存的配置 / Load saved config
        self.load_saved_settings()
    
    def create_widgets(self):
        """
        创建界面组件
        Create UI components
        
        创建文件选择按钮、开始/停止按钮和日志显示区域
        Creates file selection button, start/stop buttons, and log display area
        """
        # 主框架 / Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置网格权重 / Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(3, weight=1)
        
        # === 文件选择区域 / File Selection Area ===
        file_frame = ttk.LabelFrame(main_frame, text="文件选择 / File Selection", padding="10")
        file_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        file_frame.columnconfigure(1, weight=1)
        
        # 文件选择按钮 / File selection button
        self.select_file_btn = ttk.Button(
            file_frame,
            text="选择电话列表文件 / Select Phone List File",
            command=self.select_file
        )
        self.select_file_btn.grid(row=0, column=0, padx=(0, 10))
        
        # 文件路径标签 / File path label
        self.file_path_label = ttk.Label(
            file_frame,
            text="未选择文件 / No file selected",
            foreground="gray"
        )
        self.file_path_label.grid(row=0, column=1, sticky=(tk.W, tk.E))
        
        # 编号前缀输入框 / Index prefix input
        prefix_label = ttk.Label(file_frame, text="编号前缀 / Index Prefix:")
        prefix_label.grid(row=1, column=0, padx=(0, 10), pady=(10, 0), sticky=tk.W)
        
        self.prefix_entry = ttk.Entry(file_frame, width=20)
        self.prefix_entry.grid(row=1, column=1, pady=(10, 0), sticky=tk.W)
        self.prefix_entry.insert(0, "")  # 默认为空
        
        # === 高级设置区域 / Advanced Settings Area ===
        settings_frame = ttk.LabelFrame(main_frame, text="高级设置 / Advanced Settings", padding="10")
        settings_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        settings_frame.columnconfigure(1, weight=1)
        
        # 成功后发送消息输入框 / Success message input
        success_msg_label = ttk.Label(settings_frame, text="成功后发送消息 / Success Message:")
        success_msg_label.grid(row=0, column=0, padx=(0, 10), sticky=tk.W)
        
        self.success_message_entry = ttk.Entry(settings_frame, width=40)
        self.success_message_entry.grid(row=0, column=1, sticky=(tk.W, tk.E))
        self.success_message_entry.insert(0, "")  # 默认为空
        
        # 循环间隔输入框 / Loop interval input
        interval_label = ttk.Label(settings_frame, text="循环间隔(秒) / Loop Interval(s):")
        interval_label.grid(row=1, column=0, padx=(0, 10), pady=(10, 0), sticky=tk.W)
        
        self.interval_entry = ttk.Entry(settings_frame, width=10)
        self.interval_entry.grid(row=1, column=1, pady=(10, 0), sticky=tk.W)
        self.interval_entry.insert(0, "1")  # 默认1秒
        
        # 保存配置按钮 / Save config button
        self.save_config_btn = ttk.Button(
            settings_frame,
            text="保存配置 / Save Config",
            command=self.save_config
        )
        self.save_config_btn.grid(row=2, column=0, columnspan=2, pady=(10, 0))
        
        # === 控制按钮区域 / Control Buttons Area ===
        control_frame = ttk.Frame(main_frame, padding="10")
        control_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # 开始按钮 / Start button
        self.start_btn = ttk.Button(
            control_frame,
            text="开始自动化 / Start Automation",
            command=self.start_automation,
            state=tk.DISABLED
        )
        self.start_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # 停止按钮 / Stop button
        self.stop_btn = ttk.Button(
            control_frame,
            text="停止 / Stop",
            command=self.stop_automation,
            state=tk.DISABLED
        )
        self.stop_btn.pack(side=tk.LEFT)
        
        # === 日志显示区域 / Log Display Area ===
        log_frame = ttk.LabelFrame(main_frame, text="操作日志 / Operation Log", padding="10")
        log_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        # 日志文本框（带滚动条）/ Log text box (with scrollbar)
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            wrap=tk.WORD,
            width=80,
            height=20,
            state=tk.DISABLED,
            font=("Consolas", 9)
        )
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置日志文本标签 / Configure log text tags
        self.log_text.tag_config("info", foreground="black")
        self.log_text.tag_config("success", foreground="green")
        self.log_text.tag_config("warning", foreground="orange")
        self.log_text.tag_config("error", foreground="red")
        
        # 初始日志消息 / Initial log message
        self.log_message("系统已启动，请选择电话列表文件", "info")
        self.log_message("System started, please select phone list file", "info")
    
    def save_last_file_path(self, file_path: str):
        """
        保存上次选择的文件路径
        Save last selected file path
        
        Args:
            file_path: 文件路径 / File path
        """
        try:
            # 确保 config 目录存在
            self.last_file_path_config.parent.mkdir(parents=True, exist_ok=True)
            
            # 保存文件路径
            with open(self.last_file_path_config, 'w', encoding='utf-8') as f:
                f.write(file_path)
        except Exception as e:
            # 保存失败不影响主流程
            pass
    
    def load_saved_settings(self):
        """
        加载保存的设置
        Load saved settings
        """
        try:
            # 从配置中加载设置
            if 'user_settings' in self.config:
                settings = self.config['user_settings']
                
                # 加载编号前缀
                if 'index_prefix' in settings:
                    self.prefix_entry.delete(0, tk.END)
                    self.prefix_entry.insert(0, settings['index_prefix'])
                
                # 加载成功消息
                if 'success_message' in settings:
                    self.success_message_entry.delete(0, tk.END)
                    self.success_message_entry.insert(0, settings['success_message'])
                
                # 加载循环间隔
                if 'loop_interval' in settings:
                    self.interval_entry.delete(0, tk.END)
                    self.interval_entry.insert(0, str(settings['loop_interval']))
        except Exception as e:
            # 加载失败不影响主流程
            pass
    
    def save_config(self):
        """
        保存配置
        Save configuration
        """
        try:
            # 获取当前设置
            index_prefix = self.prefix_entry.get().strip()
            success_message = self.success_message_entry.get().strip()
            
            # 验证循环间隔
            try:
                loop_interval = float(self.interval_entry.get().strip())
                if loop_interval < 0:
                    raise ValueError("循环间隔不能为负数")
            except ValueError:
                self.log_message("错误: 循环间隔必须是有效的数字 / Error: Loop interval must be a valid number", "error")
                return
            
            # 更新配置
            if 'user_settings' not in self.config:
                self.config['user_settings'] = {}
            
            self.config['user_settings']['index_prefix'] = index_prefix
            self.config['user_settings']['success_message'] = success_message
            self.config['user_settings']['loop_interval'] = loop_interval
            
            # 保存到文件
            config_path = Path("config/config.json")
            config_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(config_path, 'w', encoding='utf-8') as f:
                import json
                json.dump(self.config, f, indent=4, ensure_ascii=False)
            
            self.log_message("✓ 配置已保存 / Configuration saved", "success")
            
        except Exception as e:
            self.log_message(f"✗ 保存配置失败 / Failed to save config: {str(e)}", "error")
    
    def load_last_file(self):
        """
        加载上次选择的文件
        Load last selected file
        """
        try:
            # 检查配置文件是否存在
            if not self.last_file_path_config.exists():
                return
            
            # 读取文件路径
            with open(self.last_file_path_config, 'r', encoding='utf-8') as f:
                file_path = f.read().strip()
            
            # 检查文件是否存在
            if not file_path or not Path(file_path).exists():
                return
            
            # 保存文件路径
            self.selected_file_path = file_path
            
            # 更新文件路径标签
            self.file_path_label.config(
                text=file_path,
                foreground="black"
            )
            
            # 加载电话列表
            self.load_phone_list(file_path)
            
            # 记录日志
            self.log_message(f"✓ 自动加载上次文件: {Path(file_path).name}", "info")
            
        except Exception as e:
            # 加载失败不影响主流程
            pass
    
    def select_file(self):
        """
        处理文件选择
        Handle file selection
        
        打开文件对话框，仅允许选择txt文件
        Opens file dialog, only allows txt files
        """
        # 获取初始目录（如果有上次文件，使用其目录）
        initial_dir = Path.cwd()
        if self.selected_file_path:
            initial_dir = Path(self.selected_file_path).parent
        
        # 打开文件对话框 / Open file dialog
        file_path = filedialog.askopenfilename(
            title="选择电话列表文件 / Select Phone List File",
            filetypes=[
                ("文本文件 / Text Files", "*.txt"),
                ("所有文件 / All Files", "*.*")
            ],
            initialdir=initial_dir
        )
        
        # 如果用户取消选择 / If user cancels selection
        if not file_path:
            return
        
        # 保存文件路径 / Save file path
        self.selected_file_path = file_path
        
        # 保存到配置文件 / Save to config file
        self.save_last_file_path(file_path)
        
        # 更新文件路径标签 / Update file path label
        self.file_path_label.config(
            text=file_path,
            foreground="black"
        )
        
        # 加载电话列表 / Load phone list
        self.load_phone_list(file_path)
    
    def load_phone_list(self, file_path: str):
        """
        加载电话列表
        Load phone list
        
        Args:
            file_path: 文件路径 / File path
        """
        try:
            # 使用PhoneListLoader加载 / Load using PhoneListLoader
            self.phone_list = self.phone_loader.load_from_file(file_path)
            
            # 记录成功日志 / Log success
            self.log_message(
                f"✓ 成功加载 {len(self.phone_list)} 个电话号码",
                "success"
            )
            self.log_message(
                f"✓ Successfully loaded {len(self.phone_list)} phone numbers",
                "success"
            )
            
            # 启用开始按钮 / Enable start button
            if len(self.phone_list) > 0:
                self.start_btn.config(state=tk.NORMAL)
            else:
                self.log_message("警告: 文件中没有有效的电话号码", "warning")
                self.log_message("Warning: No valid phone numbers in file", "warning")
        
        except FileNotFoundError:
            self.log_message(f"✗ 错误: 文件不存在: {file_path}", "error")
            self.log_message(f"✗ Error: File not found: {file_path}", "error")
        
        except PermissionError:
            self.log_message(f"✗ 错误: 没有读取权限: {file_path}", "error")
            self.log_message(f"✗ Error: No read permission: {file_path}", "error")
        
        except Exception as e:
            self.log_message(f"✗ 错误: 加载文件失败: {str(e)}", "error")
            self.log_message(f"✗ Error: Failed to load file: {str(e)}", "error")
    
    def start_automation(self):
        """
        启动自动化
        Start automation
        
        创建后台线程运行自动化循环，更新按钮状态，将日志回调传递给AutomationController
        Creates background thread to run automation loop, updates button states, passes log callback to AutomationController
        
        需求 / Requirements: 6.2, 6.3
        """
        if self.is_running:
            self.log_message("警告: 自动化已在运行中 / Warning: Automation already running", "warning")
            return
        
        if not self.phone_list:
            self.log_message("错误: 没有电话号码可处理 / Error: No phone numbers to process", "error")
            return
        
        self.log_message("开始自动化... / Starting automation...", "info")
        
        # 更新按钮状态 / Update button states
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.select_file_btn.config(state=tk.DISABLED)
        
        self.is_running = True
        
        # 创建图像识别器 / Create image recognizer
        image_paths = {
            'start': self.config['images']['start_path'],
            'create': self.config['images']['create_path'],
            'succ': self.config['images']['succ_path'],
            'cancel': self.config['images']['cancel_path']
        }
        image_recognizer = ImageRecognizer(
            image_paths=image_paths,
            confidence=self.config['recognition']['confidence']
        )
        
        # 创建自动化执行器 / Create automation executor
        automation_executor = AutomationExecutor(
            operation_delay=self.config['automation']['operation_delay'],
            input_delay=self.config['automation']['input_delay']
        )
        
        # 检查是否启用 Android 输入模式
        use_android_input = self.config.get('android_input', {}).get('enabled', False)
        
        # 获取编号前缀 / Get index prefix
        index_prefix = self.prefix_entry.get().strip()
        
        # 获取成功消息 / Get success message
        success_message = self.success_message_entry.get().strip()
        
        # 获取循环间隔 / Get loop interval
        try:
            loop_interval = float(self.interval_entry.get().strip())
            if loop_interval < 0:
                loop_interval = 0
        except ValueError:
            self.log_message("警告: 循环间隔无效，使用默认值1秒 / Warning: Invalid loop interval, using default 1s", "warning")
            loop_interval = 1.0
        
        # 创建自动化控制器 / Create automation controller
        self.automation_controller = AutomationController(
            phone_list=self.phone_list,
            image_recognizer=image_recognizer,
            automation_executor=automation_executor,
            logger=self.log_message,  # 传递日志回调 / Pass log callback
            max_retries=self.config['recognition']['max_retries'],
            skip_on_failure=self.config['failure_handling']['skip_on_failure'],
            max_consecutive_failures=self.config['failure_handling']['max_consecutive_failures'],
            timeout=self.config['recognition']['timeout'],
            retry_interval=self.config['recognition']['retry_interval'],
            click_offsets=self.config.get('click_offsets'),  # 传递偏移量配置 / Pass offset configuration
            use_android_input=use_android_input,  # 传递 Android 输入模式标志
            index_prefix=index_prefix,  # 传递编号前缀
            success_message=success_message,  # 传递成功消息
            loop_interval=loop_interval  # 传递循环间隔
        )
        
        if use_android_input:
            self.log_message("✨ Android 输入模式已启用 / Android input mode enabled", "info")
        
        # 创建后台线程运行自动化循环 / Create background thread to run automation loop
        self.automation_thread = threading.Thread(
            target=self._run_automation_loop,
            daemon=True
        )
        self.automation_thread.start()
        
        self.log_message("自动化线程已启动 / Automation thread started", "success")
    
    def stop_automation(self):
        """
        停止自动化
        Stop automation
        
        发送停止信号给AutomationController，等待线程安全退出，更新按钮状态，记录停止日志
        Sends stop signal to AutomationController, waits for thread to exit safely, updates button states, logs stop message
        
        需求 / Requirements: 6.4, 6.5
        """
        if not self.is_running:
            self.log_message("警告: 自动化未在运行 / Warning: Automation not running", "warning")
            return
        
        self.log_message("正在停止自动化... / Stopping automation...", "warning")
        
        # 发送停止信号给AutomationController / Send stop signal to AutomationController
        if self.automation_controller:
            self.automation_controller.stop()
        
        # 等待线程安全退出 / Wait for thread to exit safely
        if self.automation_thread and self.automation_thread.is_alive():
            self.log_message("等待自动化线程退出... / Waiting for automation thread to exit...", "info")
            self.automation_thread.join(timeout=5.0)  # 最多等待5秒 / Wait up to 5 seconds
            
            if self.automation_thread.is_alive():
                self.log_message("警告: 自动化线程未能及时退出 / Warning: Automation thread did not exit in time", "warning")
            else:
                self.log_message("自动化线程已安全退出 / Automation thread exited safely", "success")
        
        # 更新按钮状态 / Update button states
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.select_file_btn.config(state=tk.NORMAL)
        
        self.is_running = False
        
        # 记录停止日志 / Log stop message
        self.log_message("自动化已停止 / Automation stopped", "info")
    
    def log_message(self, message: str, level: str = "info"):
        """
        添加日志消息（线程安全）
        Add log message (thread-safe)
        
        在日志框中追加带时间戳的日志消息
        Appends timestamped log message to log box
        
        此方法是线程安全的，可以从任何线程调用
        This method is thread-safe and can be called from any thread
        
        Args:
            message: 日志消息 / Log message
            level: 日志级别 / Log level ("info", "success", "warning", "error")
        """
        # 获取当前时间戳 / Get current timestamp
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 将日志消息放入队列 / Put log message into queue
        self.log_queue.put((timestamp, message, level))
    
    def _process_log_queue(self):
        """
        处理日志队列（内部方法）
        Process log queue (internal method)
        
        从队列中取出日志消息并显示到界面
        Takes log messages from queue and displays them on UI
        
        此方法在主线程中定期调用，确保UI更新的线程安全
        This method is called periodically in main thread to ensure thread-safe UI updates
        """
        try:
            # 处理队列中的所有消息 / Process all messages in queue
            while True:
                # 非阻塞获取消息 / Non-blocking get message
                timestamp, message, level = self.log_queue.get_nowait()
                
                # 格式化日志消息 / Format log message
                log_entry = f"[{timestamp}] {message}\n"
                
                # 启用文本框编辑 / Enable text box editing
                self.log_text.config(state=tk.NORMAL)
                
                # 插入日志消息 / Insert log message
                self.log_text.insert(tk.END, log_entry, level)
                
                # 自动滚动到底部 / Auto-scroll to bottom
                self.log_text.see(tk.END)
                
                # 禁用文本框编辑 / Disable text box editing
                self.log_text.config(state=tk.DISABLED)
                
        except queue.Empty:
            # 队列为空，正常情况 / Queue is empty, normal case
            pass
        
        # 定期调用自己以处理新消息 / Schedule self to process new messages
        # 每100毫秒检查一次队列 / Check queue every 100ms
        self.root.after(100, self._process_log_queue)
    
    def _flush_log_queue(self):
        """
        立即处理日志队列中的所有消息（用于测试）
        Immediately process all messages in log queue (for testing)
        
        此方法用于测试环境，确保所有日志消息立即显示
        This method is for testing environment to ensure all log messages are displayed immediately
        """
        try:
            while True:
                timestamp, message, level = self.log_queue.get_nowait()
                log_entry = f"[{timestamp}] {message}\n"
                self.log_text.config(state=tk.NORMAL)
                self.log_text.insert(tk.END, log_entry, level)
                self.log_text.see(tk.END)
                self.log_text.config(state=tk.DISABLED)
        except queue.Empty:
            pass
        
        # 更新界面 / Update UI
        self.root.update_idletasks()
    

    def _run_automation_loop(self):
        """
        在后台线程中运行自动化循环
        Run automation loop in background thread
        
        此方法在单独的线程中执行，避免阻塞GUI主线程
        This method runs in a separate thread to avoid blocking the GUI main thread
        """
        try:
            # 启动自动化控制器 / Start automation controller
            self.automation_controller.start()
            
            # 自动化完成后更新UI状态 / Update UI state after automation completes
            if self.is_running:
                # 使用after方法在主线程中更新UI / Use after method to update UI in main thread
                self.root.after(0, self._automation_completed)
        
        except Exception as e:
            # 记录错误 / Log error
            self.log_message(f"自动化循环发生错误 / Error in automation loop: {str(e)}", "error")
            # 在主线程中更新UI / Update UI in main thread
            self.root.after(0, self._automation_error)
    
    def _automation_completed(self):
        """
        自动化完成后的回调（在主线程中执行）
        Callback after automation completes (executed in main thread)
        
        更新按钮状态并显示完成消息
        Updates button states and displays completion message
        """
        if self.is_running:
            self.is_running = False
            
            # 更新按钮状态 / Update button states
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            self.select_file_btn.config(state=tk.NORMAL)
            
            # 显示统计信息 / Display statistics
            if self.automation_controller:
                stats = self.automation_controller.get_statistics()
                self.log_message(
                    f"自动化完成 / Automation completed - "
                    f"总计 / Total: {stats['total_processed']}, "
                    f"成功 / Success: {stats['total_success']}, "
                    f"失败 / Failed: {stats['total_failed']}",
                    "success"
                )
    
    def _automation_error(self):
        """
        自动化发生错误后的回调（在主线程中执行）
        Callback after automation error (executed in main thread)
        
        更新按钮状态
        Updates button states
        """
        if self.is_running:
            self.is_running = False
            
            # 更新按钮状态 / Update button states
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            self.select_file_btn.config(state=tk.NORMAL)
    
    def on_closing(self):
        """
        处理窗口关闭事件
        Handle window close event
        
        重写窗口关闭事件，确保自动化循环被停止并清理资源
        Overrides window close event, ensures automation loop is stopped and resources are cleaned up
        
        需求 / Requirements: 5.5
        """
        if self.is_running:
            self.log_message("窗口关闭中，正在停止自动化... / Window closing, stopping automation...", "warning")
            
            # 发送停止信号 / Send stop signal
            if self.automation_controller:
                self.automation_controller.stop()
            
            # 等待线程退出 / Wait for thread to exit
            if self.automation_thread and self.automation_thread.is_alive():
                self.automation_thread.join(timeout=3.0)  # 最多等待3秒 / Wait up to 3 seconds
            
            self.is_running = False
        
        # 清理资源 / Clean up resources
        self.automation_controller = None
        self.automation_thread = None
        
        # 销毁窗口 / Destroy window
        self.root.destroy()
    
    def run(self):
        """
        运行主窗口
        Run main window
        
        启动Tkinter主循环
        Starts Tkinter main loop
        """
        self.root.mainloop()
