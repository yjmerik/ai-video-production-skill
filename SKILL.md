---
name: gpt-seedance-video
category: media
description: 
  使用 GPT-Image-2 生成高质量起始帧，Seedance 2.0 图生视频，支持双Provider（ZenMux统一协议 / 原生直连）。
  包含体育直播、故事板、游戏实机、视频逆向复刻四大玩法。视频逆向分析使用豆包视觉模型。
version: 3.0.0
author: hermes-agent
dependencies:
  # Provider A (ZenMux) — 当前可用 ✅
  - google-genai  # pip install google-genai（已安装 ✅）
  - httpx
  - Pillow
  # Provider B (原生) — 待安装 ⏳
  - openai        # 已安装 ✅
  # - volcengine-python-sdk[ark]  # 待安装，pip install 'volcengine-python-sdk[ark]'
  # 后期制作 — 已安装 ✅
  - edge-tts      # pip install edge-tts（Microsoft Edge TTS 语音合成）✅
  - ffmpeg        # sudo apt-get install -y ffmpeg（视频合成/转场/音频混合）✅
env:
  - ZENMUX_API_KEY      # Provider A: ZenMux 统一Key（推荐，一个搞定全部）✅ 可用
  - OPENAI_API_KEY      # Provider B: 原生OpenAI Key（备用）
  - ARK_API_KEY         # Provider B: 火山方舟Ark Key（备用）
---

# GPT-Image-2 + Seedance 2.0 视频制作

## 概述

AI 视频制作工作流：用 **GPT-Image-2** 生成高质量起始帧/故事板，再用 **Seedance 2.0** 图生视频。
视频逆向分析使用**豆包视觉模型**（火山引擎）逐帧提取结构化提示词。
支持双 Provider 架构（ZenMux 统一 / OpenAI+火山引擎原生）。

## 触发条件

当用户要求以下任一场景时加载本技能：
- 制作视频、生成视频、AI 视频
- 体育直播镜头、比赛画面
- 故事板视频、分镜视频、动画片段
- 游戏实机录屏、游戏画面
- 视频逆向、复刻视频、参考视频生成
- Seedance、图生视频、文生视频

## 双 Provider 架构

| | Provider A: ZenMux (推荐) | Provider B: 原生直连 |
|---|---|---|
| 生图 | Google GenAI SDK → `openai/gpt-image-2` | OpenAI SDK → `gpt-image-2` |
| 视频 | Google GenAI SDK → `bytedance/doubao-seedance-2.0` | 火山方舟 Ark → `doubao-seedance-2-0-260128` |
| 分析 | Google GenAI SDK → 豆包视觉模型 | 火山方舟 Ark → `doubao-seed-vision` |
| Key | `ZENMUX_API_KEY` 一个 | `OPENAI_API_KEY` + `ARK_API_KEY` |

**选择逻辑**：有 `ZENMUX_API_KEY` 用 Provider A，否则用 Provider B。

## 依赖安装

```bash
# 核心依赖（视频生成）
pip install google-genai httpx Pillow

# 后期制作（已预装 ✅）
pip install edge-tts     # Microsoft Edge TTS 语音合成
sudo apt-get install -y ffmpeg  # 视频转场/音频混合

# 原生直连（备用）
pip install openai "volcengine-python-sdk[ark]"
```

## 四种玩法

### 玩法 1: 体育赛事直播镜头 🏀

```
用户描述场景 → GPT-Image-2 生成起始帧(超写实体育直播截图)
            → Seedance 2.0 详细运动镜头提示词 → 生成5-10秒视频
```

**提示词关键要素**：
- 浅景深 (shallow depth of field)
- 压缩画质 (compressed broadcast quality)
- 运动模糊 (motion blur)
- 自动对焦呼吸 (autofocus breathing)
- 手持瑕疵 (handheld shake)
- 电视台水印/比分栏/计时器

详见 `templates/sports-broadcast.md`

### 玩法 2: 故事板→视频 📖

```
用户描述故事 → GPT-Image-2 生成分镜故事板(单张图包含多个格子)
            → Seedance 2.0 "根据故事板生成视频"
```

**提示词关键要素**：
- 故事板角色形象放一旁保持一致性
- 指定画面节奏和转场
- 明确场景顺序

详见 `templates/storyboard-video.md`

### 玩法 3: 游戏实机录屏 🎮

```
用户描述游戏 → GPT-Image-2 多张一致性图片(角色/菜单/场景)
            → Seedance 2.0 提示词驱动交互动作
```

**提示词关键要素**：
- 利用 GPT-Image-2 一致性生成菜单界面
- 武器切换/技能释放等动态效果
- 游戏UI元素（血条/小地图/技能CD）

详见 `templates/game-footage.md`

### 玩法 4: 视频逆向复刻 🔄

```
用户提供参考视频 → 豆包视觉模型逐帧分析
               → 提取结构化提示词(运镜+主体+风格+光影)
               → 用户修改内容 → Seedance 2.0 生成新视频
```

**提示词关键要素**：
- 豆包视觉模型逐帧分析
- 提取：镜头类型、运动方向、焦距、光影、色调、质感
- Seedance 提示词上限 2000 字

详见 `templates/video-reverse.md`

## 🚀 快速开始：一键自动生成

**用户只需输入场景描述，Skill 自动完成全部流程！**

```
用户: "生成一段篮球扣篮的直播镜头视频"
  ↓ Skill 自动执行
  1. 识别为"体育直播"玩法
  2. 自动生成故事板提示词
  3. GPT-Image-2 生成起始帧
  4. Seedance 2.0 生成视频
  5. 输出视频文件
```

**执行方式**：
```bash
# CLI 一键生成
python scripts/video_pipeline.py auto --scene "篮球扣篮直播镜头" --duration 5

# 或通过 Hermes 直接对话
"帮我生成一段篮球扣篮的直播镜头视频"
```

---

## 核心工作流

```
PLAN → IMAGE → REVIEW → VIDEO → NARRATE → MERGE → DOC
```

### ⚠️ 视频连贯性策略（关键）

**分镜间视觉不连贯是最大痛点。以下是经过验证的连贯性策略：**

#### 策略 1: 提示词一致性锚点
在所有分镜的提示词中固定以下要素：
- **固定色彩调色板**：如 "warm golden tones, teal shadows, coral highlights"
- **固定光线方向**：如 "natural sunlight from upper left, warm ambient fill"
- **固定视觉风格**：如 "cinematic film grain, shallow depth of field, anamorphic bokeh"
- **固定角色外观**：如 "young woman in flowing white dress, long dark hair"

```
# 每个提示词开头都加一个 "visual anchor" 块:
VISUAL_ANCHOR = "consistent style: warm golden palette, sunlight from upper left, cinematic film grain, shallow depth of field"

image_prompt = f"{VISUAL_ANCHOR}. {scene_specific_description}. Frame {i} of {total}."
video_prompt = f"{VISUAL_ANCHOR}. {camera_movement}. {scene_action}."
```

#### 策略 2: 首尾帧衔接提示
在 Video Prompt 中暗示与前后分镜的衔接：
```
# 分镜 2 的视频提示词示例：
"Continuing from a grand entrance hall, camera smoothly transitions to..."
```

#### 策略 3: xfade 转场
合成时使用 ffmpeg xfade 滤镜做 0.5 秒交叉渐变，消除硬切感。

#### 策略 4: 统一调色后处理
```bash
# 对所有片段应用统一的色彩调整（如果色调有偏差）
for f in clip_*.mp4; do
    ffmpeg -y -i "$f" -vf "eq=brightness=0.05:contrast=1.1:saturation=1.1" -c:v libx264 -crf 18 "graded_$f"
done
```

#### 策略 5: 背景音乐统一氛围
用同一首背景音乐贯穿全片，旁白覆盖在音乐之上，音频连贯性可弥补视觉跳跃。

### Step 1: PLAN（自动规划）
- 识别玩法类型（体育/故事板/游戏/逆向）
- **自动生成故事板**：将用户场景描述拆解为分镜
- 为每个分镜生成 GPT-Image-2 提示词 + Seedance 提示词
- 确认视频参数（时长、分辨率、宽高比）

**故事板自动生成模板**：
```
输入: "篮球扣篮直播镜头"
→ 分镜1: 球员持球推进 (中景/侧跟镜头)
→ 分镜2: 起跳腾空 (仰角/慢动作)
→ 分镜3: 暴力扣篮 (特写/正面)
```

### Step 2: IMAGE（生成起始帧）
- 调用 GPT-Image-2 为每个分镜生成图片
- 体育/游戏：逐分镜生成起始帧
- 故事板：先生成完整分镜图，再拆帧
- 逆向：跳过（用户已有参考图）

### Step 3: REVIEW（用户确认）
- 展示生成的图片给用户
- 确认提示词
- 用户可要求重新生成或修改

### Step 4: VIDEO（批量生成视频）
- 对每个分镜调用 Seedance 2.0（异步任务）
- 可批量并行提交，轮询等待
- 图生视频（起始帧 + 提示词）

### Step 5: OUTPUT（输出结果）
- 下载视频文件到项目目录
- 生成 prompts.json 记录所有提示词
- 获取每个片段时长（用于后续同步）

### Step 5.5: NARRATE（生成旁白）⚠️ 必需
- 根据每个分镜自动生成旁白文案（8-12秒/段）
- 使用 Edge TTS 合成语音（`edge-tts` 已安装 ✅）
- 推荐语音：`zh-CN-YunxiNeural`（男/纪录片）或 `zh-CN-XiaoxiaoNeural`（女/广告）
- 旁白时长需匹配对应视频片段时长
- 如旁白过长，用 `atempo` 加速；过短，用 `apad` 补静音
- 详见下方 "Step 5.5: NARRATE" 详细说明

### Step 6: MERGE（工业级合成）⚠️ 必需
- **不要用简单 concat！** 使用 xfade 交叉渐变转场（0.3~0.8秒）
- 转场效果：fade（默认）、slideleft、dissolve、radial 等
- 混合旁白 + 背景音乐（音乐音量降至 15%）
- 最终输出：h264 + aac 192kbps，工业级质量
- 详见下方 "Step 6: MERGE" 详细说明

### Step 7: DOC（生成飞书文档）⚠️ 必需
- 上传起始帧图片 + 视频片段 + 完整视频到飞书云盘
- 为用户添加所有文件的 full_access 权限
- 创建飞书文档包含：prompt、分镜、旁白文案、起始帧链接、视频链接
- 详见下方 "Step 7: DOC" 详细说明

## API 调用模式

### Provider A (ZenMux) — 统一 Google GenAI SDK

```python
from google import genai
from google.genai import types
import os

client = genai.Client(
    api_key=os.environ["ZENMUX_API_KEY"],
    vertexai=True,
    http_options=types.HttpOptions(
        api_version="v1",
        base_url="https://zenmux.ai/api/vertex-ai"
    )
)

# 生图
resp = client.models.generate_images(
    model="openai/gpt-image-2",
    prompt="...",
    config=types.GenerateImagesConfig(
        number_of_images=1,
        http_options=types.HttpOptions(extra_body={
            "imageSize": "1536x1024", "quality": "high"
        })
    )
)

# 图生视频（异步三步）
operation = client.models.generate_videos(
    model="bytedance/doubao-seedance-2.0",
    image=types.Image(image_bytes=img_bytes, mime_type="image/png"),
    prompt="...",
    config=types.GenerateVideosConfig(
        aspectRatio="16:9", resolution="720p",
        durationSeconds=5, generateAudio=True
    )
)
while not operation.done:
    time.sleep(15)
    operation = client.operations.get(operation)

# 视频逆向分析
analysis = client.models.generate_content(
    model="bytedance/doubao-seed-2.0-pro",
    contents=[
        types.Part.from_bytes(data=video_bytes, mime_type="video/mp4"),
        "逐帧分析运镜方式、主体运动轨迹、画面风格特征..."
    ]
)
```

### Provider B (原生直连)

```python
# 生图: OpenAI SDK
from openai import OpenAI
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
resp = client.images.generate(model="gpt-image-2", prompt="...", size="1536x1024", quality="high")

# 图生视频: 火山方舟 Ark SDK
from volcenginesdkarkruntime import Ark
ark = Ark(api_key=os.getenv("ARK_API_KEY"))
task = ark.contents.generations.tasks.create(
    model="doubao-seedance-2-0-260128",
    content=[...], resolution="720p", ratio="16:9", duration=5, generate_audio=True
)

# 视频分析: Ark SDK responses API + 文件上传
```

详见 `references/api-guide.md` 获取完整参数和错误处理。

## 参数说明

### GPT-Image-2 生图参数

| 参数 | 类型 | 说明 | 推荐值 |
|------|------|------|--------|
| model | string | `openai/gpt-image-2` | - |
| prompt | string | 文本描述（英文效果更好） | - |
| size | string | 图片尺寸 | `1536x1024`(16:9) |
| quality | string | `low`/`medium`/`high` | `high` |
| n | int | 生成数量 | 1 |
| output_format | string | `png`/`jpeg`/`webp` | `png` |

### Seedance 2.0 视频参数

| 参数 | 类型 | 说明 | 范围 |
|------|------|------|------|
| model | string | `bytedance/doubao-seedance-2.0` | - |
| prompt | string | 视频描述（≤2000字） | - |
| image | bytes | 起始帧图片 | <20MB |
| aspectRatio | string | 宽高比 | `16:9`/`9:16`/`1:1` |
| resolution | string | 分辨率 | `720p`/`1080p` |
| durationSeconds | int | 时长(秒) | 5, 8, 10 |
| generateAudio | bool | 生成音频 | true/false |

## 提示词编写规范

### Seedance 提示词结构（≤2000字）

```
[画面描述] 主体是什么，在做什么，穿着什么
[运镜描述] 摄像机如何运动（前推/后拉/横移/环绕/跟随）
[光影描述] 光源方向、色调、氛围
[画质风格] 分辨率感、颗粒度、色彩风格
[音频提示] 环境音/对话/音乐（如果 generateAudio=True）
```

### GPT-Image-2 提示词规范

- 体育直播：必须包含 "sports broadcast screenshot, shallow depth of field"
- 故事板：必须包含 "storyboard layout, multiple panels"
- 游戏画面：必须包含 "gameplay screenshot, UI elements"
- **所有提示词尽量用英文**（生图效果更好）

## 常见问题

### Q: GPT-Image-2 多张图一致性不好？
使用 `images.edit()` 或 Google GenAI 的 `edit_image()`，传入前一张作为参考图。

### Q: Seedance 提示词超限 2000 字？
先用豆包视觉模型分析输出结构化描述，再提炼简化版。核心描述运镜+3个关键动作即可。

### Q: 视频生成失败如何排查？
检查图片大小(<20MB)、提示词是否触发内容审核、模型名是否正确。

### Q: Seedance 2.0 vs 1.5-pro？
2.0 是最新版，效果更好。1.5-pro 更稳定但效果略差。ZenMux 上模型名为 `bytedance/doubao-seedance-2.0`。

### Q: 火山方舟 SDK 的 pip 包名和 import 名不一致？
正确。pip 安装：`pip install "volcengine-python-sdk[ark]"`，但 import 时是 `from volcenginesdkarkruntime import Ark`。
这是火山引擎 SDK 的特殊设计，很容易搞混。

## 项目输出结构

```
~/Videos/ai-video-{timestamp}/
├── plan.md              # 提示词规划
├── frames/              # GPT-Image-2 生成的起始帧
│   ├── frame_001.png
│   └── frame_002.png
├── clips/ (或 videos/)  # Seedance 生成的视频片段
│   ├── clip_001.mp4
│   └── clip_002.mp4
├── narrations/          # Edge TTS 生成的旁白音频
│   ├── narration_001.mp3
│   └── narration_002.mp3
├── {name}_full.mp4      # 合成最终视频（xfade 转场 + 旁白 + BGM）
├── prompts.json         # 所有提示词 + 旁白文案记录
└── feishu_final_info.json # 飞书文档信息
```

## Step 5.5: NARRATE（生成旁白）⚠️ 必需

**使用 Microsoft Edge TTS 为每个场景生成专业旁白。**

### 旁白脚本自动生成

根据故事板自动为每个分镜生成旁白文案（中文/英文均可）：
```python
# 旁白提示词模板（由 Agent 根据场景类型自动生成）
narration_templates = {
    "cinematic": "为以下场景生成一段8-12秒的旁白（{language}），语气专业、沉浸、有画面感：{scene_description}",
    "sports": "为以下体育场景生成5秒左右的解说旁白（{language}），激情澎湃：{scene_description}",
    "storyboard": "为以下故事场景生成8秒旁白（{language}），富有叙事感：{scene_description}",
}
```

### Edge TTS 语音合成

```bash
# 依赖（已安装 ✅）
pip install edge-tts

# 生成旁白音频
edge-tts --voice zh-CN-YunxiNeural --text "旁白文本" --write-media narration_001.mp3
```

### 推荐语音选择

| 用途 | 语音 | 特点 |
|------|------|------|
| 柔美女声（宣传片/旅游） | `zh-CN-XiaoyiNeural` ✅ 推荐 | 温柔冈沱，最适合酒店/旅行旁白 |
| 男声旁白（纪录片） | `zh-CN-YunxiNeural` | 沉稳大气 |
| 男声解说（体育） | `zh-CN-YunjianNeural` | 激情有力 |
| 女声旁白（广告） | `zh-CN-XiaoxiaoNeural` | 清晰专业 |
| 英文男声 | `en-US-AndrewNeural` | 自然流畅 |
| 英文女声 | `en-US-AvaNeural` | 清晰悦耳 |

### 参数格式注意

**edge-tts CLI 需使用 `=` 格式，空格分隔会失败：**
```bash
# ✔ 正确
edge-tts --voice zh-CN-XiaoyiNeural --text "旁白" --rate="-15%" --write-media=narration.mp3

# ✖ 错误（退出码 2）
edge-tts --voice zh-CN-XiaoyiNeural --text "旁白" --rate "-15%" --write-media narration.mp3
```

**推荐配置**：
- 酒店/旅游宣传: `XiaoyiNeural` + `--rate="-15%"` (更柔美)
- 体育/激烈场景: `YunjianNeural` + `--rate="+5%"` (更有力)
- 英文内容: `AvaNeural` 或 `AndrewNeural`

### 旁白音频处理

```bash
# 1. 检测旁白时长
ffprobe -v error -show_entries format=duration -of csv=p=0 narration_001.mp3

# 2. 如果旁白比视频长，加速旁白
ffmpeg -y -i narration_001.mp3 -filter:a "atempo=1.2" narration_001_fast.mp3

# 3. 如果旁白比视频短，添加尾部静音（到视频等长）
ffmpeg -y -i narration_001.mp3 -af "apad" -t {video_duration} narration_001_padded.mp3
```

## Step 6: MERGE（合成完整视频）⚠️ 必需

**工业级合成流程：交叉渐变转场 + 旁白混合 + 背景音乐**

### 6.1 视频转场合成（xfade 交叉渐变）

**不要用简单 concat！使用 xfade 滤镜实现平滑转场：**

```bash
# 检查并安装 ffmpeg
which ffmpeg || sudo apt-get install -y ffmpeg

# 获取每个片段的时长
for f in videos/clip_00*.mp4; do
    dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
    echo "$f: ${dur}s"
done
```

**xfade 转场合成（Python 脚本方式，更灵活）：**

```python
import subprocess, json

def get_duration(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout.strip())

clips = [f"videos/clip_{i:03d}.mp4" for i in range(1, N+1)]
durations = [get_duration(c) for c in clips]
transition = 0.5  # 交叉渐变时长（秒）

# 构建 ffmpeg complex filter
# 方法: 逐对应用 xfade，然后 concatenate 音频
# 对于 4 个片段:
# [0][1]xfade=transition=0.5:duration=D0[v01];
# [v01][2]xfade=transition=0.5:duration=D1[v012];
# [v012][3]xfade=transition=0.5:duration=D2[vout]

inputs = []
for c in clips:
    inputs.extend(["-i", c])

# Calculate offsets for each xfade
filter_parts = []
prev_label = "0:v"
for i in range(len(clips) - 1):
    # offset = sum of previous durations - (i * transition)
    offset = sum(durations[:i+1]) - (i * transition) - transition
    out_label = f"v{i}" if i < len(clips) - 2 else "vout"
    filter_parts.append(
        f"[{prev_label}][{i+1}:v]xfade=transition=fade:duration={transition}:offset={offset:.3f}[{out_label}]"
    )
    prev_label = out_label

filter_complex = "; ".join(filter_parts)

cmd = ["ffmpeg", "-y"] + inputs + [
    "-filter_complex", filter_complex,
    "-map", "[vout]",
    "-c:v", "libx264", "-preset", "medium", "-crf", "20",
    "-an",  # 先不加音频，后面单独混合
    "videos/merged_silent.mp4"
]
subprocess.run(cmd, check=True)
```

**可用转场效果（xfade transition 参数）：**

| 效果 | 名称 | 适用场景 |
|------|------|----------|
| 淡入淡出 | `fade` | 通用，最安全 |
| 滑动 | `slideleft`/`slideright` | 旅行/空间变换 |
| 擦除 | `wipeleft`/`wiperight` | 时尚/产品展示 |
| 缩放 | `zoom` | 强调/冲击 |
| 溶解 | `dissolve` | 回忆/梦幻 |
| 光晕 | `radial` | 史诗/宏大场面 |

### 6.2 音频混合（旁白 + 背景音乐）

```bash
# Step A: 拼接所有旁白音频为一条完整音轨
ffmpeg -y -f concat -safe 0 -i narration_list.txt -c:a aac narration_full.m4a

# Step B: 混合旁白 + 背景音乐
# 旁白音量 1.0，背景音乐降低到 0.15（15%）
ffmpeg -y \
    -i narration_full.m4a \
    -i background_music.mp3 \
    -filter_complex "\
        [1:a]volume=0.15,atrim=0={total_duration},afade=t=out:st={fade_start}:d=2[bg]; \
        [0:a][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]" \
    -map "[aout]" -c:a aac -b:a 192k \
    audio_final.m4a

# Step C: 合并视频 + 混合音频
ffmpeg -y \
    -i videos/merged_silent.mp4 \
    -i audio_final.m4a \
    -c:v copy -c:a aac -b:a 192k \
    -shortest \
    videos/{name}_full.mp4
```

### 6.3 一键合成（推荐）

**将上述所有步骤合并为一个 Python 脚本，自动执行：**

```python
def produce_final_video(project_dir, clips, narrations, bg_music=None):
    """
    工业级视频合成 pipeline:
    1. xfade 转场合并视频片段
    2. 拼接旁白音轨
    3. 混合旁白 + 背景音乐
    4. 合并视频 + 音频
    """
    # ... 见 scripts/post_production.py
```

### ⚠️ 注意事项

- **xfade 的 offset 计算**：每增加一个转场，后续 offset 需减去 `transition` 时间
- **音频同步**：旁白时长必须匹配对应视频片段时长，否则会错位
- **转场时长**：推荐 0.3~0.8 秒，过长会浪费内容时间
- **如果片段格式不一致**（不同分辨率/编码），需先统一转码：
```bash
for f in videos/clip_*.mp4; do
    ffmpeg -y -i "$f" -c:v libx264 -r 24 -vf "scale=1280:720" -an "normalized_$(basename $f)"
done
```

## Step 7: DOC（生成飞书文档）⚠️ 必需

**每次完成后必须生成飞书文档，包含完整 prompt、分镜、起始帧和视频链接。**

### 文件上传
```python
# 上传到飞书云盘
url = "https://open.feishu.cn/open-apis/drive/v1/medias/upload_all"
# parent_type="explorer" 上传到云盘
# 上传起始帧图片 + 视频片段 + 完整视频
```

### 权限设置（必需）
```python
# 为用户添加所有文件和文档的 full_access 权限
# doc_type: "docx" for docs, "file" for uploaded files
requests.post(f"https://open.feishu.cn/open-apis/drive/v1/permissions/{id}/members?type={type}",
    json={"member_type": "openid", "member_id": USER_OPEN_ID, "perm": "full_access"})
```

### 文档内容结构
```
1. 标题 + 项目信息（模型/风格/参数）
2. 完整视频链接（醒目位置）
3. 制作流程
4. 每个分镜详情：
   - 图片 Prompt
   - 视频 Prompt
   - 旁白文案
   - 起始帧图片链接
   - 视频片段链接
5. 文件清单（带大小）
6. 技术说明
```

### ⚠️ 飞书 API 限制
- **block_type 27（图片）不可通过 children API 创建** → 用超链接代替
- **block_type 12/23（文件嵌入）也不支持** → 用超链接
- 文件链接格式：`https://feishu.cn/file/{file_token}`
- 使用 `te("text", link=url)` 创建可点击链接

### 完整流程脚本参考
```python
# 详见 /tmp/ai-video-hotel-promo/create_final_doc.py
# 核心步骤:
# 1. 上传完整视频到飞书云盘
# 2. 创建飞书文档
# 3. share_resource() 分享所有文件给用户 (full_access)
# 4. 写入 block 内容（prompt + 链接）
# 5. 返回文档 URL
```

## References

| 文件 | 内容 |
|------|------|
| `references/api-guide.md` | 双Provider完整API文档（参数、示例、错误处理） |
| `templates/sports-broadcast.md` | 玩法1: 体育直播提示词模板 |
| `templates/storyboard-video.md` | 玩法2: 故事板视频模板 |
| `templates/game-footage.md` | 玩法3: 游戏实机录屏模板 |
| `templates/video-reverse.md` | 玩法4: 视频逆向复刻模板 |
| `scripts/video_pipeline.py` | 自动化pipeline Python脚本（生图+生视频） |
| `scripts/post_production.py` | 工业级后期制作脚本（xfade转场 + Edge TTS旁白 + BGM混合） |

## 端到端验证记录 ✅

**2026-05-16 ZenMux Provider A 验证通过**

| 步骤 | 结果 | 耗时 |
|------|------|------|
| GPT-Image-2 生图 | ✅ 1567KB PNG | ~30s |
| Seedance 2.0 图生视频 | ✅ 3.7MB MP4 | ~240s |
| RAI 过滤 | 无 (0 filtered) | - |

**已验证可用的模型名**：
- 生图: `openai/gpt-image-2` ✅
- 视频: `bytedance/doubao-seedance-2.0` ✅（注意：不是 `volcengine/` 前缀）
- 文生视频（无图片）: `bytedance/doubao-seedance-2.0` ✅

**已验证不可用的模型名**（404 invalid_model）：
- ❌ `volcengine/doubao-seedance-2`
- ❌ `volcengine/doubao-seedance-2.0`
- ❌ `volcengine/doubao-seedance-1.5-pro`
- ❌ `bytedance/doubao-seedance-2`（缺少 `.0`）

**已验证可用的模型名**：
- 生图: `openai/gpt-image-2` ✅
- 视频: `bytedance/doubao-seedance-2.0` ✅（注意：不是 `volcengine/` 前缀）
- 文生视频（无图片）: `bytedance/doubao-seedance-2.0` ✅

**已验证不可用的模型名**（404 invalid_model）：
- ❌ `volcengine/doubao-seedance-2`
- ❌ `volcengine/doubao-seedance-2.0`
- ❌ `volcengine/doubao-seedance-1.5-pro`
- ❌ `bytedance/doubao-seedance-2`（缺少 `.0`）

**Seedance SDK `operations.get()` Bug ⚠️**（2026-05-16 验证）：
Google GenAI SDK 的 `client.operations.get()` 存在严重 bug，会导致无限轮询死循环：
- API 实际返回 `{"done": true, "response": {"videos": [{"bytesBase64Encoded": "..."}]}}`
- 但 SDK 的 `from_api_response()` 无法正确解析 `done=true`，返回 `done=None`
- 旧脚本的 `while not operation.done:` 中 `not None = True`，永久循环

**解决方案：绕过 SDK，使用原始 HTTP 轮询**

```python
import urllib.request, json, base64

API_KEY = "sk-..."
BASE = "https://zenmux.ai/api/vertex-ai"
op_name = "publishers/bytedance/models/doubao-seedance-2.0/operations/..."
resource_name = op_name.rpartition("/operations/")[0]

# Step 1: Submit via SDK (this works fine)
op = client.models.generate_videos(model="bytedance/doubao-seedance-2.0", ...)

# Step 2: Poll via raw HTTP (bypass SDK bug)
while True:
    url = f"{BASE}/v1/{resource_name}:fetchPredictOperation"
    body = json.dumps({"operationName": op_name}).encode()
    req = urllib.request.Request(url, data=body, headers={
        "x-goog-api-key": API_KEY,
        "Content-Type": "application/json",
    })
    resp = urllib.request.urlopen(req, timeout=30)
    data = json.loads(resp.read().decode())
    
    if data.get("done"):
        video_b64 = data["response"]["videos"][0]["bytesBase64Encoded"]
        break
    time.sleep(15)

# Step 3: Decode and save
video_bytes = base64.b64decode(video_b64)
with open("output.mp4", "wb") as f:
    f.write(video_bytes)
```

**生成耗时参考**：每个 5 秒视频片段约需 7-10 分钟（约 25-30 次轮询，15 秒间隔）
- clip_001: ~7min | clip_002: ~7min | clip_003: ~7min | clip_004: ~9min

**注意事项**：
- Seedance 视频生成是异步操作，需要轮询（15 秒间隔）
- `google-genai` 需要 namespace 包 `google/__init__.py`（`pkgutil.extend_path`）
- Python import 可能被终端工具误判为超时，后台执行可绕过
- 视频通过 base64 编码传输，单个最大约 5-6MB
- 如需批量生成，建议在脚本中逐个提交+轮询（而非批量提交后批量轮询）
