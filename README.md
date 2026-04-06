# VirtualStreamer

一个智能直播间弹幕监听和语音播报系统，能够实时捕获直播间弹幕、礼物和评论，并通过TTS（文字转语音）转换后推流到VLC播放。

## 功能特性

- 🎤 实时监听B站直播间弹幕
- 🗣️ 文字转语音（TTS）播报
- 📡 FFmpeg推流到VLC
- 🛡️ 自动过滤广告和敏感内容
- 💝 礼物和醒目留言自动播报

## 系统要求

- Python 3.7+
- FFmpeg
- VLC Media Player
- Linux/macOS/Windows

## 安装依赖

```bash
pip install edge-tts websockets requests
```

或者使用requirements.txt：

```bash
pip install -r requirements.txt
```

## 配置VLC

### 方法1：HTTP流媒体输出
1. 打开VLC
2. 媒体 → 流
3. 添加文件/目录/网络URL
4. 点击"流"按钮
5. 下一步 → 新建协议：HTTP
6. 端口：8888（或自定义）
7. 目标路径：/feed
8. 下一步 → 选择编码：MPEG Audio
9. 串流

### 方法2：命令行启动VLC
```bash
vlc -I dummy --sout '#http{dst=:8888/feed,mux=ts}' --intf dummy --demux=rawaud --rawaud-channels=2 --rawaud-samplerate=44100
```

## 使用方法

```bash
# 基本用法
python src/live_stream_tts.py <直播间ID>

# 指定VLC端口
python src/live_stream_tts.py <直播间ID> <端口号>
```

示例：
```bash
python src/live_stream_tts.py 123456 8888
```

## 项目结构

```
VirtualStreamer/
├── src/
│   ├── live_stream_tts.py    # 主程序
│   └── ...
├── README.md                 # 说明文档
├── requirements.txt          # 依赖列表
└── config.json               # 配置文件
```

## 配置文件

可选的配置文件 `config.json`:

```json
{
  "default_port": 8888,
  "filter_keywords": ["广告", "加群", "vx", "微信"],
  "voice_settings": {
    "voice": "zh-CN-XiaoxiaoNeural",
    "rate": "1.0",
    "volume": "1.0"
  }
}
```

## 工作原理

1. 程序连接到B站直播间的WebSocket弹幕服务器
2. 实时接收弹幕、礼物、评论等消息
3. 过滤广告和敏感内容
4. 使用TTS将有效消息转换为语音
5. 通过FFmpeg将语音推流到VLC播放

## 注意事项

- 请确保VLC已正确配置为HTTP流媒体接收
- 确保FFmpeg已安装并可在命令行调用
- 遵守直播平台的相关规定和社区准则
- 保护用户隐私，不滥用弹幕数据

## 开发计划

- [ ] 支持更多直播平台（斗鱼、虎牙等）
- [ ] 自定义播报语音和音效
- [ ] 智能消息过滤和分类
- [ ] Web界面控制台
- [ ] 消息历史记录和回放

## 贡献

欢迎提交Issue和Pull Request！

## 许可证

MIT License
