#!/usr/bin/env python3
"""
直播间弹幕监听并转语音推流到VLC
支持B站直播间弹幕转语音播报
"""
import asyncio
import websockets
import json
import requests
import subprocess
import threading
import queue
import time
import logging
from typing import Optional

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class LiveStreamTTS:
    def __init__(self, room_id: str, vlc_port: int = 8888):
        self.room_id = room_id
        self.vlc_port = vlc_port
        self.message_queue = queue.Queue()
        self.running = False
        self.tts_process = None
        
    def text_to_speech(self, text: str) -> Optional[str]:
        """
        文字转语音，返回音频文件路径
        这里可以集成各种TTS服务，比如Edge TTS或其他
        """
        try:
            # 这里使用一个示例TTS库，实际使用时需要安装相应的TTS库
            # 比如: pip install edge-tts
            import edge_tts
            
            # 生成临时音频文件
            import tempfile
            import os
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
            temp_file.close()
            
            async def generate_audio():
                communicate = edge_tts.Communicate(text, "zh-CN-XiaoxiaoNeural")
                await communicate.save(temp_file.name)
            
            # 运行异步函数
            asyncio.run(generate_audio())
            
            logger.info(f"生成TTS音频: {temp_file.name}")
            return temp_file.name
        except ImportError:
            logger.error("未安装edge-tts，请运行: pip install edge-tts")
            return None
        except Exception as e:
            logger.error(f"TTS转换失败: {e}")
            return None
    
    def play_audio_with_ffmpeg(self, audio_file: str):
        """使用FFmpeg将音频推流到VLC"""
        try:
            # FFmpeg命令，将音频推流到本地HTTP服务器
            cmd = [
                'ffmpeg',
                '-re',  # 以原始帧率读取
                '-i', audio_file,  # 输入音频文件
                '-f', 'mp3',  # 输出格式
                '-ar', '44100',  # 音频采样率
                '-ac', '2',  # 音频通道数
                '-b:a', '128k',  # 音频比特率
                '-content_type', 'audio/mpeg',
                f'http://localhost:{self.vlc_port}/feed'
            ]
            
            logger.info(f"启动FFmpeg推流: {' '.join(cmd)}")
            self.tts_process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            _, stderr = self.tts_process.communicate()
            
            if self.tts_process.returncode != 0:
                logger.error(f"FFmpeg推流失败: {stderr.decode()}")
            else:
                logger.info("FFmpeg推流完成")
                
        except Exception as e:
            logger.error(f"FFmpeg推流异常: {e}")
        finally:
            # 清理临时文件
            try:
                import os
                if os.path.exists(audio_file):
                    os.remove(audio_file)
            except:
                pass
    
    def handle_message(self, msg_data: dict):
        """处理直播间消息"""
        try:
            cmd = msg_data.get('cmd', '')
            
            if cmd == 'DANMU_MSG':  # 弹幕消息
                info = msg_data.get('info', [])
                if len(info) > 2:
                    username = info[2][1] if len(info[2]) > 1 else '匿名用户'
                    content = info[1] if len(info) > 1 else ''
                    
                    if content.strip():  # 如果弹幕内容不为空
                        # 过滤敏感词和广告
                        if self.is_valid_message(content):
                            announcement = f"收到弹幕，{username}说，{content}"
                            logger.info(f"处理弹幕: {announcement}")
                            
                            # 转语音
                            audio_file = self.text_to_speech(announcement)
                            if audio_file:
                                # 推流到VLC
                                self.play_audio_with_ffmpeg(audio_file)
            
            elif cmd == 'SEND_GIFT':  # 礼物消息
                data = msg_data.get('data', {})
                if data:
                    username = data.get('uname', '匿名用户')
                    gift_name = data.get('giftName', '未知礼物')
                    gift_num = data.get('num', 1)
                    
                    announcement = f"感谢{username}赠送的{gift_num}个{gift_name}"
                    logger.info(f"处理礼物: {announcement}")
                    
                    audio_file = self.text_to_speech(announcement)
                    if audio_file:
                        self.play_audio_with_ffmpeg(audio_file)
            
            elif cmd == 'SUPER_CHAT_MESSAGE':  # 醒目留言
                data = msg_data.get('data', {})
                if data:
                    username = data.get('user_info', {}).get('uname', '匿名用户')
                    message = data.get('message', '')
                    
                    announcement = f"醒目留言，{username}说，{message}"
                    logger.info(f"处理醒目留言: {announcement}")
                    
                    audio_file = self.text_to_speech(announcement)
                    if audio_file:
                        self.play_audio_with_ffmpeg(audio_file)
                        
        except Exception as e:
            logger.error(f"处理消息异常: {e}")
    
    def is_valid_message(self, content: str) -> bool:
        """检查消息是否有效（过滤广告、敏感词等）"""
        content = content.lower().strip()
        
        # 过滤关键词
        filter_keywords = [
            '关注', '扣', '1', '加群', 'vx', 'wechat', 'qq', '微信', 
            'q群', 'tg', '电报', '广告', '购买', '私信', '联系'
        ]
        
        for keyword in filter_keywords:
            if keyword in content:
                return False
        
        # 检查是否全是数字或特殊字符
        if len(content) < 2:
            return False
            
        return True
    
    async def listen_bilibili_live(self):
        """监听B站直播间弹幕"""
        uri = f"ws://broadcastlv.chat.bilibili.com:2244/sub"
        
        # 连接参数
        join_room_data = {
            'uid': 0,
            'roomid': int(self.room_id),
            'protover': 2,
            'platform': 'web',
            'clientver': '1.14.3',
            'type': 2,
            'key': ''
        }
        
        # 将数据打包
        import struct
        def pack_data(data, op):
            body = json.dumps(data).encode()
            header = struct.pack('>IHHII', len(body) + 16, 16, 1, op, 1)
            return header + body
        
        try:
            async with websockets.connect(uri) as websocket:
                # 发送进房消息
                join_package = pack_data(join_room_data, 7)
                await websocket.send(join_package)
                logger.info(f"已连接到直播间 {self.room_id}")
                
                # 发送心跳包
                heartbeat_package = pack_data({}, 2)
                
                while self.running:
                    # 发送心跳
                    await websocket.send(heartbeat_package)
                    
                    # 等待消息
                    try:
                        recv_data = await asyncio.wait_for(websocket.recv(), timeout=30)
                        
                        # 解析消息
                        if isinstance(recv_data, bytes):
                            # 简单解析B站协议（实际需要更复杂的解析）
                            import zlib
                            try:
                                # 尝试解压
                                decompressed = zlib.decompress(recv_data[16:])
                                msg_json = json.loads(decompressed.decode())
                                
                                # 处理消息
                                self.handle_message(msg_json)
                            except:
                                # 如果不是压缩数据，尝试直接解析
                                try:
                                    msg_json = json.loads(recv_data.decode('utf-8'))
                                    self.handle_message(msg_json)
                                except:
                                    pass
                    except asyncio.TimeoutError:
                        logger.warning("接收消息超时，重新发送心跳")
                        continue
                        
        except websockets.exceptions.ConnectionClosed:
            logger.warning("直播间连接关闭")
        except Exception as e:
            logger.error(f"直播间监听异常: {e}")
    
    def start(self):
        """启动监听"""
        self.running = True
        logger.info("开始监听直播间...")
        
        # 启动WebSocket监听（在独立线程中）
        def run_websocket():
            asyncio.run(self.listen_bilibili_live())
        
        ws_thread = threading.Thread(target=run_websocket, daemon=True)
        ws_thread.start()
        
        try:
            # 主循环
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("收到中断信号")
        finally:
            self.stop()
    
    def stop(self):
        """停止监听"""
        self.running = False
        if self.tts_process:
            self.tts_process.terminate()

def main():
    import sys
    
    if len(sys.argv) < 2:
        print("用法: python live_stream_tts.py <直播间ID> [VLC端口]")
        print("示例: python live_stream_tts.py 123456 8888")
        return
    
    room_id = sys.argv[1]
    vlc_port = int(sys.argv[2]) if len(sys.argv) > 2 else 8888
    
    print(f"开始监听直播间 {room_id}，VLC端口 {vlc_port}")
    
    streamer = LiveStreamTTS(room_id, vlc_port)
    streamer.start()

if __name__ == "__main__":
    main()
