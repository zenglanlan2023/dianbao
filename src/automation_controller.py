#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自动化控制器模块
Automation Controller Module

负责协调自动化流程的执行，管理电话号码处理循环
Responsible for coordinating automation workflow execution and managing phone number processing loop
"""

import time
from typing import List, Callable, Optional, Dict
from enum import Enum

from src.image_recognizer import ImageRecognizer
from src.automation_executor import AutomationExecutor
from src.android_input_handler import AndroidInputHandler


class AutomationStatus(Enum):
    """
    自动化状态枚举
    Automation Status Enum
    """
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"


class AutomationController:
    """
    自动化控制器类
    Automation Controller Class
    
    协调图像识别器和自动化执行器，实现完整的电话号码自动输入流程
    Coordinates image recognizer and automation executor to implement complete phone number auto-input workflow
    """
    
    def __init__(
        self,
        phone_list: List[str],
        image_recognizer: ImageRecognizer,
        automation_executor: AutomationExecutor,
        logger: Optional[Callable[[str], None]] = None,
        max_retries: int = 3,
        skip_on_failure: bool = True,
        max_consecutive_failures: int = 5,
        timeout: int = 10,
        retry_interval: float = 0.5,
        click_offsets: Optional[Dict[str, Dict[str, int]]] = None,
        use_android_input: bool = False,
        index_prefix: str = "",
        success_message: str = "",
        loop_interval: float = 1.0
    ):
        """
        初始化自动化控制器
        Initialize automation controller
        
        Args:
            phone_list: 电话号码列表 / Phone number list
            image_recognizer: 图像识别器实例 / Image recognizer instance
            automation_executor: 自动化执行器实例 / Automation executor instance
            logger: 可选的日志回调函数 / Optional logging callback function
            max_retries: 图像查找最大重试次数 / Maximum retries for image finding
            skip_on_failure: 失败时是否跳过继续处理下一个 / Whether to skip and continue on failure
            max_consecutive_failures: 触发警告的最大连续失败次数 / Maximum consecutive failures to trigger warning
            timeout: 图像查找超时时间（秒） / Image finding timeout (seconds)
            retry_interval: 图像查找重试间隔（秒） / Image finding retry interval (seconds)
            click_offsets: 点击位置偏移配置 / Click position offset configuration
        """
        self.phone_list = phone_list.copy()
        self.image_recognizer = image_recognizer
        self.automation_executor = automation_executor
        self.logger = logger if logger else self._default_logger
        self.max_retries = max_retries
        self.skip_on_failure = skip_on_failure
        self.max_consecutive_failures = max_consecutive_failures
        self.timeout = timeout
        self.retry_interval = retry_interval
        self.use_android_input = use_android_input
        self.index_prefix = index_prefix  # 保存编号前缀
        self.success_message = success_message  # 保存成功消息
        self.loop_interval = loop_interval  # 保存循环间隔
        
        # 如果启用 Android 输入，创建 AndroidInputHandler
        if use_android_input:
            self.android_handler = AndroidInputHandler()
        else:
            self.android_handler = None
        
        # 点击偏移配置 / Click offset configuration
        if click_offsets is None:
            # 使用默认偏移量 / Use default offsets
            self.click_offsets = {
                "sub_step_1": {"x": -124, "y": -487},
                "sub_step_2": {"x": -28, "y": -274},
                "sub_step_3": {"x": -126, "y": -193}
            }
        else:
            self.click_offsets = click_offsets
        
        # 状态管理 / State management
        self._status = AutomationStatus.STOPPED
        self._current_index = 0
        self._consecutive_failures = 0
        self._total_processed = 0
        self._total_success = 0
        self._total_failed = 0
    
    @staticmethod
    def _default_logger(message: str):
        """
        默认日志函数
        Default logger function
        
        Args:
            message: 日志消息 / Log message
        """
        print(f"[AutomationController] {message}")
    
    def _log(self, message: str):
        """
        记录日志
        Log message
        
        Args:
            message: 日志消息 / Log message
        """
        if self.logger:
            self.logger(message)
    
    @property
    def status(self) -> AutomationStatus:
        """
        获取当前状态
        Get current status
        
        Returns:
            当前自动化状态 / Current automation status
        """
        return self._status
    
    @property
    def is_running(self) -> bool:
        """
        检查是否正在运行
        Check if running
        
        Returns:
            如果正在运行返回True / True if running
        """
        return self._status == AutomationStatus.RUNNING
    
    def process_single_phone(self, phone: str, phone_index: int) -> bool:
        """
        处理单个电话号码的完整操作序列
        Process complete operation sequence for a single phone number
        
        操作序列 / Operation sequence:
        第1步: 找到start.png并点击 / Step 1: Find and click start.png
        第2步: 找到create.png（不点击），执行4个分步操作 / Step 2: Find create.png (don't click), execute 4 sub-steps
          分步1: 点击create.png位置偏移(x-124, y-487)，输入当前电话序号
          分步2: 点击create.png位置偏移(x-28, y-274)，输入5次回退键，然后输入电话号码
          分步3: 点击create.png位置偏移(x-126, y-193)
          分步4: 点击create.png所在位置
        第3步: 检查结果 / Step 3: Check result
          - 如果出现succ.png: 按ESC键，返回第1步
          - 如果出现cancel.png: 点击它，返回第2步
        
        Args:
            phone: 电话号码 / Phone number
            phone_index: 电话序号（从1开始） / Phone index (starting from 1)
        
        Returns:
            如果处理成功返回True，否则返回False / True if successful, False otherwise
        """
        try:
            # 显示循环开始信息 / Display loop start information
            self._log("=" * 80)
            self._log(f"📞 第 {phone_index} 次循环 | Loop #{phone_index}")
            self._log(f"📱 电话号码: {phone} | Phone Number: {phone}")
            self._log("=" * 80)
            
            # 第1步: 查找并点击start.png（最多尝试4次）/ Step 1: Find and click start.png (max 4 attempts)
            self._log("🔍 [第1步] 正在查找start.png... | [Step 1] Looking for start.png...")
            
            start_location = None
            max_start_attempts = 4
            step1_operations = []  # 记录步骤1执行的操作
            
            for start_attempt in range(1, max_start_attempts + 1):
                if start_attempt > 1:
                    self._log(f"🔄 第{start_attempt}次尝试查找start.png | Attempt {start_attempt} to find start.png")
                
                # 查找start.png
                step1_operations.append(f"尝试{start_attempt}: 查找start.png")
                start_location = self.image_recognizer.wait_for_image(
                    'start',
                    timeout=2,  # 减少超时时间加快速度
                    retry_interval=0.3
                )
                
                if start_location is not None:
                    # 找到了start.png，退出循环
                    self._log(f"✓ 找到start.png，位置: {start_location} | Found start.png at: {start_location}")
                    step1_operations.append(f"尝试{start_attempt}: 找到start.png")
                    break
                
                # 没找到start.png
                self._log(f"⚠️  未找到start.png | start.png not found")
                step1_operations.append(f"尝试{start_attempt}: 未找到start.png")
                
                if start_attempt < max_start_attempts:
                    # 不是最后一次尝试，按ESC键并等待
                    self._log(f"   ⌨️  按ESC键 | Pressing ESC")
                    step1_operations.append(f"尝试{start_attempt}: 按ESC键")
                    self.automation_executor.press_key('esc')
                    time.sleep(1)  # 等待1秒
                    step1_operations.append(f"尝试{start_attempt}: 等待1秒")
            
            # 检查是否找到start.png
            if start_location is None:
                self._log("")
                self._log("❌ " + "=" * 78)
                self._log(f"❌ 错误: 尝试{max_start_attempts}次后仍未找到start.png，停止程序")
                self._log(f"❌ Error: start.png not found after {max_start_attempts} attempts, stopping program")
                self._log("")
                self._log("📋 步骤1执行的操作记录 | Step 1 Operations Log:")
                for i, op in enumerate(step1_operations, 1):
                    self._log(f"   {i}. {op}")
                self._log("=" * 80)
                # 停止整个自动化
                self.stop()
                return False
            
            # 找到start.png，点击它
            self._log(f"👆 点击start.png | Clicking start.png")
            self.automation_executor.click_at(start_location[0], start_location[1])
            time.sleep(0.5)  # 等待界面响应
            
            # 第2步: 查找create.png并执行分步操作 / Step 2: Find create.png and execute sub-steps
            self._log("")
            self._log("🔍 [第2步] 开始执行分步操作... | [Step 2] Starting sub-steps...")
            
            self._log(f"   🔍 正在查找create.png... | Looking for create.png...")
            create_location = self.image_recognizer.wait_for_image(
                'create',
                timeout=self.timeout,
                retry_interval=self.retry_interval
            )
            
            if create_location is None:
                self._log(f"❌ 错误: 未找到create.png | Error: create.png not found")
                return False
            
            self._log(f"   ✓ 找到create.png，位置: {create_location} | Found at: {create_location}")
            
            # 获取偏移量配置 / Get offset configuration
            offset1 = self.click_offsets.get("sub_step_1", {"x": -124, "y": -487})
            offset2 = self.click_offsets.get("sub_step_2", {"x": -28, "y": -274})
            offset3 = self.click_offsets.get("sub_step_3", {"x": -126, "y": -193})
            
            # 分步1: 点击create.png位置偏移，输入当前电话序号（带前缀）- 使用粘贴方式
            import pyperclip
            import pydirectinput
            
            index_text = f"{self.index_prefix}{phone_index}"
            self._log(f"   📝 [分步1] 输入序号: {index_text} | Input index: {index_text}")
            self._log(f"      偏移位置: (x{offset1['x']:+d}, y{offset1['y']:+d}) | Offset: (x{offset1['x']:+d}, y{offset1['y']:+d})")
            offset_x1 = create_location[0] + offset1['x']
            offset_y1 = create_location[1] + offset1['y']
            self.automation_executor.click_at(offset_x1, offset_y1)
            time.sleep(0.2)
            
            # 清空剪贴板 → 设置内容 → 粘贴
            self._log(f"      📋 清空并设置剪贴板: {index_text} | Clear and set clipboard: {index_text}")
            pyperclip.copy('')  # 清空剪贴板
            time.sleep(0.05)
            pyperclip.copy(index_text)  # 设置正确内容
            time.sleep(0.1)
            
            # 验证剪贴板内容
            clipboard_content = pyperclip.paste()
            self._log(f"      📋 剪贴板当前内容: {clipboard_content} | Clipboard content: {clipboard_content}")
            
            pydirectinput.keyDown('ctrl')
            time.sleep(0.05)
            pydirectinput.press('v')
            time.sleep(0.05)
            pydirectinput.keyUp('ctrl')
            time.sleep(0.2)
            
            # 分步2: 点击create.png位置偏移，输入电话号码 - 使用粘贴方式
            self._log(f"   📱 [分步2] 输入电话: {phone} | Input phone: {phone}")
            self._log(f"      偏移位置: (x{offset2['x']:+d}, y{offset2['y']:+d}) | Offset: (x{offset2['x']:+d}, y{offset2['y']:+d})")
            offset_x2 = create_location[0] + offset2['x']
            offset_y2 = create_location[1] + offset2['y']
            
            # 点击输入框
            self.automation_executor.click_at(offset_x2, offset_y2)
            time.sleep(0.2)
            
            # 清空剪贴板 → 设置内容 → 粘贴
            self._log(f"      📋 清空并设置剪贴板: {phone} | Clear and set clipboard: {phone}")
            pyperclip.copy('')  # 清空剪贴板
            time.sleep(0.05)
            pyperclip.copy(phone)  # 设置正确内容
            time.sleep(0.1)
            
            # 验证剪贴板内容
            clipboard_content = pyperclip.paste()
            self._log(f"      📋 剪贴板当前内容: {clipboard_content} | Clipboard content: {clipboard_content}")
            
            pydirectinput.keyDown('ctrl')
            time.sleep(0.05)
            pydirectinput.press('v')
            time.sleep(0.05)
            pydirectinput.keyUp('ctrl')
            time.sleep(0.2)
            
            self._log(f"      ✓ 输入完成 | Input completed")
            time.sleep(0.2)
            
            # 分步3: 点击create.png位置偏移
            self._log(f"   👆 [分步3] 点击第三个位置 | Click third position")
            self._log(f"      偏移位置: (x{offset3['x']:+d}, y{offset3['y']:+d}) | Offset: (x{offset3['x']:+d}, y{offset3['y']:+d})")
            offset_x3 = create_location[0] + offset3['x']
            offset_y3 = create_location[1] + offset3['y']
            self.automation_executor.click_at(offset_x3, offset_y3)
            time.sleep(0.3)
            
            # 分步4: 点击create.png所在位置
            self._log(f"   👆 [分步4] 点击create.png | Click create.png")
            self.automation_executor.click_at(create_location[0], create_location[1])
            time.sleep(1)  # 等待处理结果
            
            # 第3步: 检查结果（循环最多3次）/ Step 3: Check result (max 3 loops)
            self._log("")
            self._log("🔍 [第3步] 检查处理结果... | [Step 3] Checking result...")
            
            max_check_attempts = 3
            result_found = False
            
            for check_attempt in range(1, max_check_attempts + 1):
                if check_attempt > 1:
                    self._log(f"   🔄 第{check_attempt}次检查结果 | Result check attempt {check_attempt}")
                
                # 先检查是否出现succ.png
                self._log("   🔍 查找succ.png... | Looking for succ.png...")
                succ_location = self.image_recognizer.wait_for_image(
                    'succ',
                    timeout=3,
                    retry_interval=0.3
                )
                
                if succ_location is not None:
                    result_found = True
                    self._log(f"   ✓ 找到succ.png，位置: {succ_location} | Found succ.png at: {succ_location}")
                    
                    # 如果设置了成功消息，发送消息
                    if self.success_message:
                        self._log(f"   💬 发送成功消息: {self.success_message} | Sending success message: {self.success_message}")
                        try:
                            # 1. 点击输入框位置 (x-300, y+30)
                            input_x = succ_location[0] - 300
                            input_y = succ_location[1] + 30
                            self._log(f"      👆 点击输入框位置: ({input_x}, {input_y}) | Clicking input field at: ({input_x}, {input_y})")
                            self.automation_executor.click_at(input_x, input_y)
                            time.sleep(0.3)

                            self.automation_executor.click_at(input_x, input_y)
                            time.sleep(0.3)
                            
                            # 2. 清空剪贴板 → 设置内容 → 粘贴
                            self._log(f"      📋 清空并设置剪贴板: {self.success_message} | Clear and set clipboard")
                            pyperclip.copy('')  # 清空剪贴板
                            time.sleep(0.05)
                            pyperclip.copy(self.success_message)  # 设置正确内容
                            time.sleep(0.1)
                            
                            # 验证剪贴板内容
                            clipboard_content = pyperclip.paste()
                            self._log(f"      📋 剪贴板当前内容: {clipboard_content} | Clipboard content: {clipboard_content}")
                            
                            pydirectinput.keyDown('ctrl')
                            time.sleep(0.05)
                            pydirectinput.press('v')
                            time.sleep(0.05)
                            pydirectinput.keyUp('ctrl')
                            time.sleep(0.3)
                            
                            # 3. 点击发送按钮位置 (x+90, y+30)
                            send_x = succ_location[0] + 90
                            send_y = succ_location[1] + 30
                            self._log(f"      👆 点击发送按钮位置: ({send_x}, {send_y}) | Clicking send button at: ({send_x}, {send_y})")
                            self.automation_executor.click_at(send_x, send_y)
                            time.sleep(0.5)  # 等待0.5秒
                            
                            self._log(f"      ✓ 消息发送完成 | Message sent successfully")
                        except Exception as e:
                            self._log(f"      ⚠️  发送消息失败: {e} | Failed to send message: {e}")
                    
                    self._log(f"   ⌨️  按ESC键 | Pressing ESC")
                    self.automation_executor.press_key('esc')
                    time.sleep(0.5)
                    self._log("")
                    self._log("🎉 " + "=" * 78)
                    self._log(f"✅ 成功处理电话号码: {phone} | Successfully processed: {phone}")
                    self._log("=" * 80)
                    return True
                
                # 检查是否出现cancel.png
                self._log("   🔍 查找cancel.png... | Looking for cancel.png...")
                cancel_location = self.image_recognizer.wait_for_image(
                    'cancel',
                    timeout=3,
                    retry_interval=0.3
                )
                
                if cancel_location is not None:
                    result_found = True
                    self._log(f"   ⚠️  找到cancel.png（输入失败）| Found cancel.png (input failed)")
                    self._log(f"   👆 点击cancel.png | Clicking cancel.png")
                    self.automation_executor.click_at(cancel_location[0], cancel_location[1])
                    time.sleep(0.5)
                    
                    # 按ESC键并检查是否出现start.png，直到出现为止
                    self._log(f"   ⌨️  按ESC键退回到步骤1 | Pressing ESC to return to step 1")
                    max_esc_attempts = 5  # 最多按5次ESC
                    for esc_count in range(1, max_esc_attempts + 1):
                        self._log(f"      按ESC键 (第{esc_count}次) | Pressing ESC (attempt {esc_count})")
                        self.automation_executor.press_key('esc')
                        time.sleep(0.5)
                        
                        # 检查是否出现start.png
                        self._log(f"      🔍 检查start.png是否出现... | Checking for start.png...")
                        start_check = self.image_recognizer.wait_for_image(
                            'start',
                            timeout=2,
                            retry_interval=0.3
                        )
                        
                        if start_check is not None:
                            self._log(f"      ✓ 已返回到步骤1（找到start.png）| Returned to step 1 (found start.png)")
                            break
                        else:
                            self._log(f"      ⚠️  未找到start.png，继续按ESC | start.png not found, continuing...")
                    else:
                        # 如果按了最大次数还没找到start.png
                        self._log(f"      ⚠️  警告: 按了{max_esc_attempts}次ESC仍未找到start.png | Warning: start.png not found after {max_esc_attempts} ESC presses")
                    
                    # 跳过当前电话号码，继续下一个
                    self._log("")
                    self._log("⏭️  " + "=" * 78)
                    self._log(f"⏭️  输入失败，跳过当前号码: {phone} | Input failed, skipping: {phone}")
                    self._log("=" * 80)
                    return False
                
                # 如果既没有succ也没有cancel
                if check_attempt < max_check_attempts:
                    self._log(f"   ⚠️  未找到succ.png或cancel.png，等待后重试 | Neither found, waiting and retrying")
                    time.sleep(1)
            
            # 如果3次检查都没有找到结果
            if not result_found:
                self._log("")
                self._log(f"   ⚠️  3次检查都未找到结果，按ESC退回到步骤1 | No result found after 3 checks, pressing ESC to return to step 1")
                
                # 按ESC键并检查是否出现start.png，直到出现为止
                max_esc_attempts = 5  # 最多按5次ESC
                for esc_count in range(1, max_esc_attempts + 1):
                    self._log(f"      按ESC键 (第{esc_count}次) | Pressing ESC (attempt {esc_count})")
                    self.automation_executor.press_key('esc')
                    time.sleep(0.5)
                    
                    # 检查是否出现start.png
                    self._log(f"      🔍 检查start.png是否出现... | Checking for start.png...")
                    start_check = self.image_recognizer.wait_for_image(
                        'start',
                        timeout=2,
                        retry_interval=0.3
                    )
                    
                    if start_check is not None:
                        self._log(f"      ✓ 已返回到步骤1（找到start.png）| Returned to step 1 (found start.png)")
                        break
                    else:
                        self._log(f"      ⚠️  未找到start.png，继续按ESC | start.png not found, continuing...")
                else:
                    # 如果按了最大次数还没找到start.png
                    self._log(f"      ⚠️  警告: 按了{max_esc_attempts}次ESC仍未找到start.png | Warning: start.png not found after {max_esc_attempts} ESC presses")
                
                # 跳过当前电话号码，继续下一个
                self._log("")
                self._log("⏭️  " + "=" * 78)
                self._log(f"⏭️  未找到结果，跳过当前号码: {phone} | No result found, skipping: {phone}")
                self._log("=" * 80)
                return False
            
        except Exception as e:
            self._log("")
            self._log("❌ " + "=" * 78)
            self._log(f"❌ 处理失败: {phone} | Failed to process: {phone}")
            self._log(f"   错误: {str(e)} | Error: {str(e)}")
            self._log("=" * 80)
            return False
    
    def start(self):
        """
        启动自动化循环
        Start automation loop
        
        循环处理电话列表中的所有号码，直到完成或被停止
        Loops through all phone numbers in the list until completion or stopped
        """
        if self._status == AutomationStatus.RUNNING:
            self._log("⚠️  警告: 自动化已在运行中 | Warning: Automation already running")
            return
        
        self._status = AutomationStatus.RUNNING
        self._consecutive_failures = 0
        self._total_processed = 0
        self._total_success = 0
        self._total_failed = 0
        
        # 显示启动信息
        self._log("")
        self._log("🚀 " + "=" * 78)
        self._log("🚀 开始自动化循环 | Starting Automation Loop")
        self._log(f"📊 电话总数: {len(self.phone_list)} | Total phones: {len(self.phone_list)}")
        self._log("=" * 80)
        self._log("")
        
        # 循环处理每个电话号码 / Loop through each phone number
        for index, phone in enumerate(self.phone_list):
            # 检查是否被停止 / Check if stopped
            if self._status != AutomationStatus.RUNNING:
                self._log("")
                self._log("⏹️  " + "=" * 78)
                self._log("⏹️  自动化循环已停止 | Automation loop stopped")
                self._log("=" * 80)
                break
            
            self._current_index = index
            self._total_processed += 1
            
            # 处理单个电话号码（序号从1开始） / Process single phone number (index starts from 1)
            success = self.process_single_phone(phone, index + 1)
            
            if success:
                self._total_success += 1
                self._consecutive_failures = 0
            else:
                self._total_failed += 1
                self._consecutive_failures += 1
                
                # 检查连续失败次数 / Check consecutive failures
                if self._consecutive_failures >= self.max_consecutive_failures:
                    self._log("")
                    self._log(f"⚠️  警告: 连续失败 {self._consecutive_failures} 次 | Warning: {self._consecutive_failures} consecutive failures")
                
                # 如果不跳过失败，则停止 / If not skipping failures, stop
                if not self.skip_on_failure:
                    self._log("")
                    self._log("⏹️  由于失败且未启用跳过，停止自动化 | Stopping due to failure (skip not enabled)")
                    break
                else:
                    self._log("")
                    self._log(f"⏭️  跳过失败的电话号码，继续处理下一个 | Skipping failed phone, continuing to next")
                    self._log("")
            
            # 循环间隔暂停 / Loop interval pause
            if self.loop_interval > 0 and index < len(self.phone_list) - 1:
                self._log(f"⏸️  暂停 {self.loop_interval} 秒... | Pausing for {self.loop_interval} seconds...")
                time.sleep(self.loop_interval)
        
        # 循环结束 / Loop ended
        if self._status == AutomationStatus.RUNNING:
            self._status = AutomationStatus.STOPPED
            self._log("")
            self._log("🏁 " + "=" * 78)
            self._log("🏁 自动化循环完成 | Automation Loop Completed")
            self._log("-" * 80)
            self._log(f"📊 统计信息 | Statistics:")
            self._log(f"   总计处理: {self._total_processed} 个 | Total Processed: {self._total_processed}")
            self._log(f"   ✅ 成功: {self._total_success} 个 | Success: {self._total_success}")
            self._log(f"   ❌ 失败: {self._total_failed} 个 | Failed: {self._total_failed}")
            success_rate = (self._total_success / self._total_processed * 100) if self._total_processed > 0 else 0
            self._log(f"   📈 成功率: {success_rate:.1f}% | Success Rate: {success_rate:.1f}%")
            self._log("=" * 80)
            self._log("")
    
    def stop(self):
        """
        停止自动化循环
        Stop automation loop
        
        设置停止标志，当前操作完成后循环将终止
        Sets stop flag, loop will terminate after current operation completes
        """
        if self._status == AutomationStatus.RUNNING:
            self._log("")
            self._log("⏹️  正在停止自动化循环... | Stopping automation loop...")
            self._status = AutomationStatus.STOPPED
        else:
            self._log("⚠️  自动化未在运行 | Automation not running")
    
    def get_statistics(self) -> Dict[str, int]:
        """
        获取统计信息
        Get statistics
        
        Returns:
            包含统计信息的字典 / Dictionary containing statistics
        """
        return {
            'total_phones': len(self.phone_list),
            'total_processed': self._total_processed,
            'total_success': self._total_success,
            'total_failed': self._total_failed,
            'consecutive_failures': self._consecutive_failures,
            'current_index': self._current_index
        }
    
    def reset(self):
        """
        重置控制器状态
        Reset controller state
        
        重置所有计数器和状态，但保留电话列表
        Resets all counters and status, but keeps phone list
        """
        self._status = AutomationStatus.STOPPED
        self._current_index = 0
        self._consecutive_failures = 0
        self._total_processed = 0
        self._total_success = 0
        self._total_failed = 0
        self._log("控制器状态已重置 / Controller state reset")
