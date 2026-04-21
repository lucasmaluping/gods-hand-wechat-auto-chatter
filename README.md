# 上帝之手 (God's Hand) - 微信自动化聊天助手

🚀 **上帝之手** 是一个基于计算机视觉 (OCR) 和大语言模型 (LLM) 的 macOS 微信自动化工具。它能够模拟真人视角，“看”到侧边栏的未读消息，通过白名单过滤无关骚扰，并调用本地或云端大模型生成自然、智能的回复。

本项目由 **北京研析文化发展有限公司** 开发并开源。

## 核心特性

- **视觉驱动**：真正的“看图说话”。通过 Swift 编写的高性能未读红点检测器，精准定位消息。
- **智能过滤**：支持关键词/联系人白名单。在“翻牌子”点击前先识别姓名，绝不乱回群消息。
- **自然对话**：接入本地 LLM (如 Qwen/Llama 系列)，生成的回复简洁、自然，像真人一样思考。
- **免 API 执行**：使用剪贴板注入技术，支持原生中文输入，无乱码，不触碰微信私有协议。
- **隐私加固**：所有截图均存储在本地 `scratch/` 目录并自动清理，生产环境安全无虞。

## 快速指南

### 1. 环境准备
- **操作系统**: macOS
- **依赖工具**:
  - `cliclick`: 用于模拟鼠标操作 (`brew install cliclick`)
  - `Swift`: 用于编译红点检测器 (macOS 自带)
  - `Python 3.9+`: 核心控制逻辑

### 2. 编译组件
在项目根目录下运行：
```bash
# 编译未读红点检测器
swiftc unread_detector.swift -o unread_detector

# 编译 OCR 桥接工具
swiftc ocr_bridge.swift -o ocr_tool
```

### 3. 配置参数
修改 `chat_controller.py` 顶部的配置区：
```python
MODEL = "你的模型名称"
BASE_URL = "你的模型 API 地址"
API_KEY = "你的 API Key"
```

### 4. 启动启动
```bash
# 精准回复模式 (推荐)
python3 chat_controller.py "好友名字1" "好友名字2"

# 全量自动模式 (慎用)
python3 chat_controller.py
```

## 技术架构

- **感知层**: 基于 Apple Vision 框架的 OCR + 像素级颜色对比。
- **逻辑层**: Python 状态机，负责轮询扫描、上下文管理和决策转发。
- **执行层**: AppleScript 驱动的应用激活 + `pbcopy` 剪贴板注入。

## 免责声明
本项目仅供学习和研究自动化技术使用。请遵守微信服务协议，严禁用于任何形式的营销骚扰、电信诈骗等违法违规活动。开发者及 **北京研析文化发展有限公司** 不对因使用本工具导致的账号封禁或其他法律责任负责。

## 关于我们
- **出品**: 北京研析文化发展有限公司
- **GitHub**: [lucasmaluping](https://github.com/lucasmaluping)
- **联系邮箱**: mlpabcd@sina.com

---
*If this project helps you, give it a ⭐️!*
