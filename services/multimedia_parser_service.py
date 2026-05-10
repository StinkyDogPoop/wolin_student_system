"""
多媒体解析服务
处理图像、视频、音频、文档的解析，转换为AI可理解的数据
"""

import os
import json
import base64
import tempfile
from typing import Optional, Dict, List, Any
from dataclasses import dataclass

from utils.logger import get_logger
from services.file_storage_service import file_storage_service, FileType, FileInfo

logger = get_logger(__name__)


@dataclass
class ParsedResult:
    """解析结果"""
    success: bool
    content: str  # AI可理解的文本描述
    raw_data: Optional[Dict] = None  # 原始数据
    media_type: str = "text"  # text, image, video, audio
    error: Optional[str] = None


class ImageParser:
    """图像解析器"""
    
    @staticmethod
    def parse_image(image_path: str) -> ParsedResult:
        """
        解析图像 - 使用通义千问VL模型进行图像理解
        
        Args:
            image_path: 图像文件路径
            
        Returns:
            ParsedResult: 解析结果
        """
        try:
            import dashscope
            from dashscope import MultiModalConversation
            
            api_key = os.getenv('DASHSCOPE_API_KEY')
            if not api_key:
                return ParsedResult(
                    success=False,
                    content="",
                    error="通义千问API密钥未配置"
                )
            
            # 读取图片并进行base64编码
            with open(image_path, 'rb') as f:
                img_data = base64.b64encode(f.read()).decode('utf-8')
            
            # 调用千问VL模型进行图像理解
            messages = [{
                'role': 'user',
                'content': [
                    {
                        'text': '请详细描述这张图片的内容，包括场景、人物、物品、颜色、氛围等细节。'
                               '请用简洁的语言描述，如果有文字请一并识别出来。'
                    },
                    {
                        'image': f"data:image/jpeg;base64,{img_data}"
                    }
                ]
            }]
            
            response = MultiModalConversation.call(
                model='qwen-vl-plus',
                messages=messages,
                api_key=api_key
            )
            
            if response.status_code == 200:
                content = response.output.choices[0].message.content[0]['text']
                return ParsedResult(
                    success=True,
                    content=f"【图片内容描述】{content}",
                    raw_data={"description": content},
                    media_type="image"
                )
            else:
                return ParsedResult(
                    success=False,
                    content="",
                    error=f"图像理解失败: {response.message}"
                )
                
        except Exception as e:
            logger.error(f"图像解析异常: {str(e)}")
            return ParsedResult(
                success=False,
                content="",
                error=f"图像解析异常: {str(e)}"
            )


class VideoParser:
    """视频解析器"""
    
    @staticmethod
    def extract_frames(video_path: str, num_frames: int = 4) -> List[str]:
        """
        从视频中提取关键帧
        
        Args:
            video_path: 视频文件路径
            num_frames: 提取帧数
            
        Returns:
            List[str]: 帧图片路径列表
        """
        try:
            import cv2
            
            frames_dir = tempfile.mkdtemp(prefix="video_frames_")
            cap = cv2.VideoCapture(video_path)
            
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            duration = total_frames / fps if fps > 0 else 0
            
            frame_paths = []
            
            if total_frames < num_frames:
                # 视频太短，取所有帧
                for i in range(total_frames):
                    cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                    ret, frame = cap.read()
                    if ret:
                        frame_path = os.path.join(frames_dir, f"frame_{i}.jpg")
                        cv2.imwrite(frame_path, frame)
                        frame_paths.append(frame_path)
            else:
                # 均匀采样
                interval = total_frames // num_frames
                for i in range(num_frames):
                    frame_idx = i * interval
                    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
                    ret, frame = cap.read()
                    if ret:
                        frame_path = os.path.join(frames_dir, f"frame_{i}.jpg")
                        cv2.imwrite(frame_path, frame)
                        frame_paths.append(frame_path)
            
            cap.release()
            return frame_paths
            
        except ImportError:
            logger.warning("OpenCV未安装，无法提取视频帧")
            return []
        except Exception as e:
            logger.error(f"视频帧提取异常: {str(e)}")
            return []
    
    @staticmethod
    def extract_audio(video_path: str) -> Optional[str]:
        """
        从视频中提取音频
        
        Args:
            video_path: 视频文件路径
            
        Returns:
            str: 音频文件路径
        """
        try:
            import subprocess
            
            audio_dir = tempfile.mkdtemp(prefix="video_audio_")
            audio_path = os.path.join(audio_dir, "audio.wav")
            
            # 使用ffmpeg提取音频
            cmd = [
                'ffmpeg', '-i', video_path,
                '-vn', '-acodec', 'pcm_s16le',
                '-ar', '16000', '-ac', '1',
                '-y', audio_path
            ]
            
            subprocess.run(cmd, capture_output=True, check=True)
            return audio_path
            
        except ImportError:
            logger.warning("ffmpeg/subprocess不可用，无法提取音频")
            return None
        except Exception as e:
            logger.error(f"音频提取异常: {str(e)}")
            return None
    
    @staticmethod
    def parse_video(video_path: str) -> ParsedResult:
        """
        解析视频 - 分析画面和提取音频
        
        Args:
            video_path: 视频文件路径
            
        Returns:
            ParsedResult: 解析结果
        """
        try:
            # 提取帧
            frame_paths = VideoParser.extract_frames(video_path, num_frames=4)
            
            if not frame_paths:
                return ParsedResult(
                    success=False,
                    content="",
                    error="无法提取视频帧，请确保已安装OpenCV"
                )
            
            # 使用图像理解分析每一帧
            frame_descriptions = []
            for i, frame_path in enumerate(frame_paths):
                result = ImageParser.parse_image(frame_path)
                if result.success:
                    frame_descriptions.append(f"片段{i+1}: {result.content}")
            
            # 提取音频
            audio_path = VideoParser.extract_audio(video_path)
            audio_description = ""
            if audio_path:
                audio_result = AudioParser.parse_audio(audio_path)
                if audio_result.success:
                    audio_description = f"\n【视频中的声音内容】{audio_result.content}"
            
            # 组合描述
            if frame_descriptions:
                content = "【视频内容分析】\n" + "\n".join(frame_descriptions) + audio_description
                return ParsedResult(
                    success=True,
                    content=content,
                    raw_data={
                        "frames": frame_descriptions,
                        "audio": audio_description
                    },
                    media_type="video"
                )
            else:
                return ParsedResult(
                    success=False,
                    content="",
                    error="无法分析视频内容"
                )
                
        except Exception as e:
            logger.error(f"视频解析异常: {str(e)}")
            return ParsedResult(
                success=False,
                content="",
                error=f"视频解析异常: {str(e)}"
            )


class AudioParser:
    """音频解析器"""
    
    @staticmethod
    def parse_audio(audio_path: str) -> ParsedResult:
        """
        解析音频 - 使用阿里云ASR进行语音识别
        
        Args:
            audio_path: 音频文件路径
            
        Returns:
            ParsedResult: 解析结果
        """
        try:
            import subprocess
            
            # 检查ffmpeg是否可用，先转换为标准格式
            temp_wav = None
            if not audio_path.lower().endswith('.wav'):
                temp_dir = tempfile.mkdtemp(prefix="audio_convert_")
                temp_wav = os.path.join(temp_dir, "converted.wav")
                
                cmd = [
                    'ffmpeg', '-i', audio_path,
                    '-vn', '-acodec', 'pcm_s16le',
                    '-ar', '16000', '-ac', '1',
                    '-y', temp_wav
                ]
                subprocess.run(cmd, capture_output=True, check=True)
                audio_to_process = temp_wav
            else:
                audio_to_process = audio_path
            
            # 调用阿里云ASR
            api_key = os.getenv('ALIYUN_ASR_API_KEY')
            app_key = os.getenv('ALIYUN_ASR_APP_KEY')
            
            if not api_key or not app_key:
                # 尝试使用DashScope的语音识别
                return AudioParser._parse_with_whisper(audio_path)
            
            from aliyunsdkcore.client import AliyunClient
            from aliyunsdknlscloud.runtime import MyCallback
            
            # 使用阿里云ASR SDK进行语音识别
            # 此处需要配置阿里云ASR服务
            # 具体实现取决于阿里云ASR的API文档
            
            return ParsedResult(
                success=False,
                content="",
                error="阿里云ASR服务配置不完整"
            )
            
        except ImportError:
            return AudioParser._parse_with_whisper(audio_path)
        except Exception as e:
            logger.error(f"音频解析异常: {str(e)}")
            return AudioParser._parse_with_whisper(audio_path)
    
    @staticmethod
    def _parse_with_whisper(audio_path: str) -> ParsedResult:
        """使用Whisper进行本地语音识别"""
        try:
            import os
            import whisper
            
            # 确保 ffmpeg 在 PATH 中
            ffmpeg_path = r"D:\ffmpeg\ffmpeg-2026-04-30-git-cc3ca17127-essentials_build\bin"
            if ffmpeg_path not in os.environ.get('PATH', ''):
                os.environ['PATH'] = ffmpeg_path + os.pathsep + os.environ.get('PATH', '')
            
            # 加载 Whisper 模型（使用 base 模型，平衡速度和准确性）
            model = whisper.load_model("base")
            
            # 执行语音识别
            result = model.transcribe(audio_path, language='zh')
            
            text = result.get("text", "").strip()
            if text:
                return ParsedResult(
                    success=True,
                    content=f"【语音转文字】{text}",
                    raw_data={"text": text},
                    media_type="audio"
                )
            else:
                return ParsedResult(
                    success=False,
                    content="",
                    error="语音识别未返回有效文本"
                )
                
        except Exception as e:
            logger.error(f"Whisper语音识别异常: {str(e)}")
            return ParsedResult(
                success=False,
                content="",
                error=f"语音识别服务异常: {str(e)}"
            )


class DocumentParser:
    """文档解析器"""
    
    @staticmethod
    def parse_document(file_path: str) -> ParsedResult:
        """
        解析文档 - 使用LangChain加载器
        
        Args:
            file_path: 文档文件路径
            
        Returns:
            ParsedResult: 解析结果
        """
        try:
            from langchain_community.document_loaders import (
                TextLoader,
                PDFLoader,
                UnstructuredWordDocumentLoader,
                UnstructuredPowerPointLoader,
                UnstructuredExcelLoader,
                MarkdownLoader
            )
            
            ext = os.path.splitext(file_path)[1].lower()
            content = ""
            
            # 根据文件类型选择加载器
            if ext == '.txt' or ext == '.md':
                loader = TextLoader(file_path) if ext == '.txt' else MarkdownLoader(file_path)
            elif ext == '.pdf':
                loader = PDFLoader(file_path)
            elif ext in ['.doc', '.docx']:
                loader = UnstructuredWordDocumentLoader(file_path)
            elif ext in ['.ppt', '.pptx']:
                loader = UnstructuredPowerPointLoader(file_path)
            elif ext in ['.xls', '.xlsx']:
                loader = UnstructuredExcelLoader(file_path)
            else:
                return ParsedResult(
                    success=False,
                    content="",
                    error=f"不支持的文档格式: {ext}"
                )
            
            documents = loader.load()
            
            if documents:
                for doc in documents:
                    content += doc.page_content + "\n"
                
                # 截断过长的内容
                max_length = 8000
                if len(content) > max_length:
                    content = content[:max_length] + "\n...（内容已截断）"
                
                return ParsedResult(
                    success=True,
                    content=f"【文档内容】\n{content}",
                    raw_data={"text": content, "source": file_path},
                    media_type="document"
                )
            else:
                return ParsedResult(
                    success=False,
                    content="",
                    error="文档内容为空"
                )
                
        except ImportError as e:
            logger.error(f"文档加载器未安装: {str(e)}")
            return ParsedResult(
                success=False,
                content="",
                error="文档解析功能未配置，请安装: pip install langchain-community"
            )
        except Exception as e:
            logger.error(f"文档解析异常: {str(e)}")
            return ParsedResult(
                success=False,
                content="",
                error=f"文档解析异常: {str(e)}"
            )


class RealtimeAudioParser:
    """实时音频解析器（用于语音输入）"""
    
    @staticmethod
    def parse_realtime_audio(audio_base64: str, format: str = "wav") -> ParsedResult:
        """
        解析实时音频输入（Base64编码）
        
        Args:
            audio_base64: Base64编码的音频数据
            format: 音频格式
            
        Returns:
            ParsedResult: 解析结果
        """
        try:
            import base64
            import tempfile
            
            # 解码音频数据
            audio_bytes = base64.b64decode(audio_base64)
            
            # 保存为临时文件
            temp_dir = tempfile.mkdtemp(prefix="realtime_audio_")
            temp_path = os.path.join(temp_dir, f"audio.{format}")
            
            with open(temp_path, 'wb') as f:
                f.write(audio_bytes)
            
            # 调用语音识别
            return AudioParser.parse_audio(temp_path)
            
        except Exception as e:
            logger.error(f"实时音频解析异常: {str(e)}")
            return ParsedResult(
                success=False,
                content="",
                error=f"实时音频解析异常: {str(e)}"
            )


class MultimediaParserService:
    """多媒体解析服务 - 统一入口"""
    
    def __init__(self):
        self.image_parser = ImageParser()
        self.video_parser = VideoParser()
        self.audio_parser = AudioParser()
        self.document_parser = DocumentParser()
        self.realtime_parser = RealtimeAudioParser()
    
    def parse_file(self, file_path: str, file_type: FileType = None) -> ParsedResult:
        """
        解析文件
        
        Args:
            file_path: 文件路径
            file_type: 文件类型（如果不指定则自动检测）
            
        Returns:
            ParsedResult: 解析结果
        """
        if file_type is None:
            from services.file_storage_service import FileStorageService
            ext = os.path.splitext(file_path)[1].lower()
            file_type = FileStorageService()._get_file_type_by_ext(ext)
        
        parsers = {
            FileType.IMAGE: self.image_parser.parse_image,
            FileType.VIDEO: self.video_parser.parse_video,
            FileType.AUDIO: self.audio_parser.parse_audio,
            FileType.DOCUMENT: self.document_parser.parse_document,
        }
        
        parser = parsers.get(file_type)
        if parser:
            return parser(file_path)
        
        return ParsedResult(
            success=False,
            content="",
            error=f"不支持的文件类型: {file_type}"
        )
    
    def parse_realtime_audio(self, audio_base64: str, format: str = "wav") -> ParsedResult:
        """解析实时语音输入"""
        return self.realtime_parser.parse_realtime_audio(audio_base64, format)


# 全局单例
multimedia_parser_service = MultimediaParserService()
