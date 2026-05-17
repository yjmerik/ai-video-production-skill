# 🎬 AI Video Production Skill

GPT-Image-2 + Seedance 2.0 全自动视频制作流水线。

## 概述

- **生图**：GPT-Image-2 生成高质量起始帧/故事板
- **生视频**：Seedance 2.0 图生视频（支持文生视频）
- **旁白**：Edge TTS 多语言语音合成
- **后期**：FFmpeg xfade 转场 + 旁白/BGM 混音
- **文档**：自动生成飞书文档并上传云盘

## 四种玩法

| 玩法 | 描述 |
|------|------|
| 🏀 体育直播镜头 | 超写实体育赛事转播画面 |
| 📖 故事板→视频 | 分镜脚本自动生成视频 |
| 🎮 游戏实机录屏 | 游戏画面/UI一致性生成 |
| 🔄 视频逆向复刻 | 参考视频分析→重新生成 |

## 双 Provider 架构

| | Provider A: ZenMux (推荐) | Provider B: 原生直连 |
|---|---|---|
| 生图 | `openai/gpt-image-2` | OpenAI SDK |
| 视频 | `bytedance/doubao-seedance-2.0` | 火山方舟 Ark |
| Key | `ZENMUX_API_KEY` 一个搞定 | `OPENAI_API_KEY` + `ARK_API_KEY` |

## 快速开始

```bash
# 安装依赖
pip install google-genai httpx Pillow edge-tts

# 设置 API Key
export ZENMUX_API_KEY="your-key"

# 运行
python scripts/video_pipeline.py auto --scene "篮球扣篮直播镜头" --duration 5
```

## 项目结构

```
├── SKILL.md                          # 完整技能文档（工作流/API/参数/ pitfalls）
├── scripts/
│   ├── video_pipeline.py             # 自动化 pipeline（生图+生视频）
│   └── post_production.py           # 后期制作（xfade转场+Edge TTS+BGM混合）
├── references/
│   └── api-guide.md                  # 双Provider完整API文档
└── templates/
    ├── sports-broadcast.md           # 体育直播提示词模板
    ├── storyboard-video.md           # 故事板视频模板
    ├── game-footage.md               # 游戏实机录屏模板
    ├── video-reverse.md              # 视频逆向复刻模板
    └── prompt-templates.md           # 通用提示词模板
```

## 核心工作流

```
PLAN → IMAGE → REVIEW → VIDEO → NARRATE → MERGE → DOC
```

1. **PLAN**：识别玩法类型，自动生成分镜提示词
2. **IMAGE**：GPT-Image-2 生成起始帧
3. **VIDEO**：Seedance 2.0 批量生成视频片段
4. **NARRATE**：Edge TTS 合成旁白
5. **MERGE**：xfade 转场 + 旁白/BGM 工业级合成
6. **DOC**：上传飞书云盘 + 生成文档

## 环境变量

| 变量 | 必需 | 说明 |
|------|------|------|
| `ZENMUX_API_KEY` | ✅ | ZenMux 统一 API Key |
| `OPENAI_API_KEY` | 可选 | 原生 OpenAI Key |
| `ARK_API_KEY` | 可选 | 火山方舟 Ark Key |

## License

MIT
