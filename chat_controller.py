import os
import subprocess
import time
import requests
import datetime
import sys

# --- 配置区 ---
# 本地大模型接口 (复用 summarizer.py 配置)
MODEL = "Qwen2.5-72B-AWQ"
BASE_URL = "http://10.0.0.10:8000/v1"
API_KEY = "dummy"

# 截图区域采样 (微信全屏模式下的侧边栏消息区域)
# 坐标根据 2560x1664 分辨率精准校准
# -R x,y,w,h
SCAN_REGION = "350,80,1100,650" 
LIST_REGION = "70,65,280,880" # 微信左侧消息列表区域
HEADER_REGION = "350,0,1100,80" # 微信主窗口顶部标题区域
TEMP_IMAGE = "scratch/scan.png"
LIST_IMAGE = "scratch/list.png"
HEADER_IMAGE = "scratch/header.png"
OCR_TOOL = "./ocr_tool"
UNREAD_TOOL = "./unread_detector"
CLICLICK = "/opt/homebrew/bin/cliclick"

# --- 核心函数 ---

def call_llm(user_input):
    """请求本地模型生成回复"""
    print(f"🤖 正在思考如何回复: {user_input[:50]}...")
    prompt = f"你是一个幽默、专业的聊天助手。现在你的主人正在忙，请帮他回复微信消息。\n消息内容是: {user_input}\n请给出一个简洁、自然的中文回复（不要有 AI 痕迹，像真人一样说话）："
    
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7
    }
    for i in range(3): # 最多重试 3 次
        try:
            response = requests.post(f"{BASE_URL}/chat/completions", json=payload, timeout=60)
            if response.status_code == 200:
                return response.json()['choices'][0]['message']['content'].strip()
        except Exception as e:
            print(f"⚠️ 模型请求第 {i+1} 次失败: {e}")
            time.sleep(2)
    return None

def send_message(app_name, text):
    """上帝之手：使用剪贴板注入文本并发送 (支持中文)"""
    print(f"✍️ 正在向 {app_name} 注入回复...")
    
    # 1. 将文本放入剪贴板
    try:
        process = subprocess.Popen(['pbcopy'], stdin=subprocess.PIPE)
        process.communicate(input=text.encode('utf-8'))
    except Exception as e:
        print(f"❌ 剪贴板写入失败: {e}")
        return

    # 2. 激活应用
    subprocess.run(["osascript", "-e", f'tell application "{app_name}" to activate'])
    time.sleep(0.5)
    
    # 3. 点击输入框区域确保焦点
    subprocess.run([CLICLICK, "c:1000,850"])
    time.sleep(0.3)
    
    # 4. 模拟全选清空并粘贴 (Command+A -> Backspace -> Command+V)
    script = f'''
    tell application "System Events"
        keystroke "a" using {{command down}}
        delay 0.2
        key code 51 -- Backspace
        delay 0.2
        keystroke "v" using {{command down}}
        delay 0.5
        key code 36 -- Enter
    end tell
    '''
    subprocess.run(["osascript", "-e", script])

def check_and_select_unread(whitelist=None):
    """自动化：扫描侧边栏红点，识别姓名后再决定是否点击切换"""
    # 1. 截取侧边栏区域
    time.sleep(1) # 防止频繁截屏导致的冲突
    subprocess.run(["screencapture", "-R", LIST_REGION, LIST_IMAGE])
    
    if not os.path.exists(LIST_IMAGE):
        return False
        
    # 2. 运行红点检测工具 (已更新为支持返回多个点)
    result = subprocess.run([UNREAD_TOOL, LIST_IMAGE], capture_output=True, text=True)
    coords_str = result.stdout.strip()
    
    if coords_str == "NO_UNREAD" or not coords_str:
        return False

    coords_list = coords_str.split(';')
    for coord in coords_list:
        try:
            rx, ry = map(int, coord.split(','))
            
            # 将相对区域坐标转换为全屏真实坐标 (逻辑点)
            # LIST_REGION 起始于 (70, 65)，缩放比例为 2.0
            real_x = 70 + (rx // 2)
            real_y = 65 + (ry // 2)
            
            # 如果没有白名单，直接点击第一个发现的
            if not whitelist:
                print(f"🎯 发现未读，正在切换 (坐标: {real_x}, {real_y})...")
                subprocess.run([CLICLICK, f"c:{real_x},{real_y}"])
                time.sleep(1)
                return True
            
            # 截取红点右侧一小块区域
            # real_x 是红点中心，real_x - 15 是文字起始附近，400 宽度足够覆盖长名字和图标
            check_id = f"{int(time.time()*1000)}"
            name_check_file = f"scratch/check_{check_id}.png"
            name_check_region = f"{real_x - 15},{real_y - 15},400,60"
            
            time.sleep(0.3)
            subprocess.run(["screencapture", "-R", name_check_region, name_check_file])
            
            if not os.path.exists(name_check_file):
                continue
                
            name_result = subprocess.run([OCR_TOOL, name_check_file], capture_output=True, text=True)
            candidate_name = name_result.stdout.strip().replace(" ", "").replace("\n", "")
            
            # 删除临时文件防止堆积
            try: os.remove(name_check_file)
            except: pass

            print(f"🔍 检查红点 ({real_x}, {real_y}), 识别结果: [{candidate_name}] | 目标: {whitelist}")
            
            if any(target in candidate_name for target in whitelist):
                print(f"✅ 发现白名单好友 [{candidate_name}] 发来消息，正在切换...")
                subprocess.run([CLICLICK, f"c:{real_x},{real_y}"])
                time.sleep(1)
                return True
            else:
                # 记录一下发现了谁，但不点击
                if candidate_name:
                    pass # print(f"🔍 扫过非白名单好友: {candidate_name}")
                
        except Exception as e:
            print(f"⚠️ 预识别过程出错: {e}")
            
    return False

def get_ocr_text():
    """截图主消息区并运行 OCR (带防冲突)"""
    if not os.path.exists("scratch"): os.makedirs("scratch")
    
    check_id = f"scan_{int(time.time()*1000)}"
    temp_scan_file = f"scratch/{check_id}.png"
    
    subprocess.run(["screencapture", "-R", SCAN_REGION, temp_scan_file])
    if not os.path.exists(temp_scan_file):
        return ""
        
    result = subprocess.run([OCR_TOOL, temp_scan_file], capture_output=True, text=True)
    
    # 清理
    try: os.remove(temp_scan_file)
    except: pass
    
    return result.stdout.strip()

def get_current_chat_title():
    """获取当前聊天窗口顶部的联系人姓名 (带防冲突和模糊识别)"""
    if not os.path.exists("scratch"): os.makedirs("scratch")
    
    check_id = f"header_{int(time.time()*1000)}"
    temp_header_file = f"scratch/{check_id}.png"
    
    # 截取标题栏
    subprocess.run(["screencapture", "-R", HEADER_REGION, temp_header_file])
    if not os.path.exists(temp_header_file):
        return ""
        
    result = subprocess.run([OCR_TOOL, temp_header_file], capture_output=True, text=True)
    
    # 清理
    try: os.remove(temp_header_file)
    except: pass
    
    # 将结果合并成一行，方便模糊匹配
    full_text = result.stdout.strip().replace(" ", "").replace("\n", "|")
    return full_text

def main():
    # 处理命令行参数作为白名单
    whitelist = sys.argv[1:]
    if whitelist:
        print(f"🎯 已启动精准模式，仅回复: {', '.join(whitelist)}")
    else:
        print("🚀 “上帝之手”自动聊天助手已启动 (全量模式)...")
        
    last_text = ""
    just_selected = False
    
    while True:
        try:
            # 1. 先扫描左侧侧边栏，看有没有“翻牌子”的机会
            # 如果在侧边栏已经确认是白名单并点击了，记为 True
            is_new_selection = check_and_select_unread(whitelist)
            
            # 2. 获取当前聊天窗口标题
            current_title = get_current_chat_title()
            
            # 判定权限：要么是刚才侧边栏挑中的，要么是主窗口标题匹配的
            is_allowed = False
            if not whitelist:
                is_allowed = True
            else:
                # 如果是刚才侧边栏挑中的，直接放行
                if is_new_selection:
                    is_allowed = True
                # 否则通过标题栏二次确认
                elif any(name in current_title for name in whitelist):
                    is_allowed = True
            
            # 3. 扫描右侧主聊天区
            current_text = get_ocr_text()
            
            should_reply = False
            if is_new_selection and current_text:
                if is_allowed:
                    print(f"📝 监测到白名单好友 [{current_title or '已确认'}]，检查新消息...")
                    should_reply = True
                else:
                    print(f"🙊 跳过非白名单对话: {current_title}")
                is_new_selection = False
            elif current_text and current_text != last_text:
                if last_text == "":
                    last_text = current_text
                    print(f"📊 初始状态 [{current_title}] 已记录...")
                elif is_allowed:
                    display_text = current_text.replace('\n', ' ')
                    print(f"🔔 [{current_title}] 检测到新内容: {display_text[:100]}")
                    should_reply = True
                else:
                    last_text = current_text # 记录但不回复，防止重复提示
            
            if should_reply:
                # 生成回复
                reply = call_llm(current_text)
                if reply:
                    print(f"💡 准备回复: {reply}")
                    send_message("WeChat", reply)
                    
                    time.sleep(1)
                    last_text = get_ocr_text() 
                
            time.sleep(3) 
            
        except KeyboardInterrupt:
            print("\n👋 助手已停止。")
            break
        except Exception as e:
            print(f"⚠️ 运行时错误: {e}")
            time.sleep(10)

if __name__ == "__main__":
    main()
