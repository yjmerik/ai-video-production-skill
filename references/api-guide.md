# API 完整指南 — 双 Provider 架构

## Provider A: ZenMux 统一协议（推荐）

ZenMux 是 AI 模型聚合网关，通过 **Google GenAI SDK** 统一调用所有模型。
一个 `ZENMUX_API_KEY` 搞定生图、视频、分析三步。

### 基础配置

```python
from google import genai
from google.genai import types
import os, time, base64

client = genai.Client(
    api_key=os.environ["ZENMUX_API_KEY"],
    vertexai=True,
    http_options=types.HttpOptions(
        api_version="v1",
        base_url="https://zenmux.ai/api/vertex-ai"
    )
)
```

### 1. 图片生成 — `generate_images`

**模型**: `openai/gpt-image-2`

```python
response = client.models.generate_images(
    model="openai/gpt-image-2",
    prompt="A basketball player dunking in a televised NBA game, shallow depth of field, broadcast quality",
    config=types.GenerateImagesConfig(
        number_of_images=1,
        http_options=types.HttpOptions(extra_body={
            "imageSize": "1536x1024",  # 16:9
            "quality": "high",
        })
    )
)

# 保存图片
img = response.generated_images[0].image
img.save("frame_001.png")

# 获取 bytes 用于后续视频生成
with open("frame_001.png", "rb") as f:
    img_bytes = f.read()
```

#### 参数映射表

| 功能 | 参数 | 类型 | 说明 |
|------|------|------|------|
| 图片尺寸 | `http_options.extra_body.imageSize` | string | `1024x1024`/`1536x1024`/`1024x1536`/`3840x2160` |
| 质量 | `http_options.extra_body.quality` | string | `low`/`medium`/`high` |
| 数量 | `number_of_images` | int | 1-10 |
| 输出格式 | `output_mime_type` | string | `image/png`/`image/jpeg`/`image/webp` |
| 压缩质量 | `output_compression_quality` | int | 0-100 |

### 2. 图片编辑 — `edit_image`

**保持角色一致性**的关键方法：

```python
from google.genai import types

# 编辑：传入参考图保持一致性
edit_response = client.models.edit_image(
    model="openai/gpt-image-2",
    prompt="Same character, now performing a spin move",
    reference_images=[
        types.RawReferenceImage(
            reference_id=1,
            reference_image=img  # 上一步生成的图片对象
        )
    ],
    config=types.EditImageConfig(
        number_of_images=1,
        http_options=types.HttpOptions(extra_body={
            "imageSize": "1536x1024",
            "quality": "high"
        })
    )
)
```

#### 蒙版编辑

```python
edit_response = client.models.edit_image(
    model="openai/gpt-image-2",
    prompt="Replace background with a beach scene",
    reference_images=[
        types.RawReferenceImage(reference_id=1, reference_image=original_image),
        types.MaskReferenceImage(
            reference_id=2,
            reference_image=mask_image,
            config=types.MaskReferenceConfig(mask_mode="MASK_MODE_USER_PROVIDED")
        )
    ]
)
```

### 3. 视频生成 — `generate_videos`（异步）

**模型**: `bytedance/doubao-seedance-2.0`

三步流程：提交 → 轮询 → 获取结果

```python
# Step 1: 提交任务
operation = client.models.generate_videos(
    model="bytedance/doubao-seedance-2.0",
    image=types.Image(image_bytes=img_bytes, mime_type="image/png"),
    prompt="Camera slowly pushes in, basketball player performs a slam dunk, crowd cheering in background, slow motion effect",
    config=types.GenerateVideosConfig(
        aspectRatio="16:9",
        resolution="720p",
        durationSeconds=5,
        generateAudio=True,
    )
)

print(f"任务已提交: {operation.name}")

# Step 2: 轮询等待（每15秒查一次）
while not operation.done:
    print(f"状态: {operation.done} — 等待中...")
    time.sleep(15)
    operation = client.operations.get(operation)

# Step 3: 获取结果
if operation.response and operation.response.generated_videos:
    video = operation.response.generated_videos[0]
    with open("output.mp4", "wb") as f:
        f.write(video.video.video_bytes)
    print("视频已保存: output.mp4")
else:
    print(f"生成失败: {operation.error}")
```

#### 纯文生视频（无起始帧）

```python
operation = client.models.generate_videos(
    model="bytedance/doubao-seedance-2.0",
    prompt="A golden retriever running on the beach at sunset",
    config=types.GenerateVideosConfig(
        aspectRatio="16:9",
        resolution="720p",
        durationSeconds=5,
    )
)
```

#### 视频参数

| 参数 | 类型 | 说明 | 可选值 |
|------|------|------|--------|
| prompt | string | 视频描述（≤2000字） | - |
| image | Image | 起始帧图片（可选） | - |
| aspectRatio | string | 宽高比 | `16:9`/`9:16`/`1:1` |
| resolution | string | 分辨率 | `720p`/`1080p` |
| durationSeconds | int | 时长（秒） | 5, 8, 10 |
| generateAudio | bool | 是否生成音频 | true/false |

### 4. 视频逆向分析 — `generate_content`

使用豆包视觉模型逐帧分析视频：

```python
# 读取本地视频
with open("reference.mp4", "rb") as f:
    video_bytes = f.read()

analysis = client.models.generate_content(
    model="bytedance/doubao-seed-2.0-pro",
    contents=[
        types.Part.from_bytes(data=video_bytes, mime_type="video/mp4"),
        """请逐帧分析这个视频，输出结构化描述：

1. 运镜方式：镜头运动轨迹、焦距变化、视角级别
2. 主体运动：各主体的起始位置、运动路径、速度
3. 画面风格：光线、色调、粒度、压缩感
4. 时间节奏：切换节点、动作时长
5. 音频特征：解说、环境音、背景音乐

格式要求：用具体的艺术/影视专业术语，每个场景给出5句以上精确描述，
以便之后复制到 Seedance 2.0 提示词。"""
    ]
)
print(analysis.text)
```

---

## Provider B: 原生直连（备用）

### 1. 图片生成 — OpenAI SDK

```python
from openai import OpenAI
import os

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# 文生图
response = client.images.generate(
    model="gpt-image-2",
    prompt="A basketball player dunking, broadcast quality",
    size="1536x1024",
    quality="high",
    n=1,
)

# 获取图片 URL 或 base64
image_url = response.data[0].url
# 或
image_b64 = response.data[0].b64_json

# 编辑/参考图生图
edit_response = client.images.edit(
    model="gpt-image-2",
    prompt="Same character, different pose",
    image=open("ref.png", "rb"),
    size="1536x1024",
)
```

#### 参数

| 参数 | 类型 | 说明 |
|------|------|------|
| model | string | `gpt-image-2` |
| prompt | string | 文本描述 |
| size | string | `1024x1024`/`1536x1024`/`1024x1536` |
| quality | string | `low`/`medium`/`high`/`auto` |
| n | int | 生成数量 |
| output_format | string | `png`/`jpeg`/`webp` |
| background | string | `transparent`/`opaque`/`auto` |

### 2. 视频生成 — 火山方舟 Ark SDK

```python
from volcenginesdkarkruntime import Ark
import os, time

client = Ark(api_key=os.getenv("ARK_API_KEY"))

# 提交异步任务
task = client.contents.generations.tasks.create(
    model="doubao-seedance-2-0-260128",
    content=[
        {"type": "text", "text": "镜头缓慢前推..."},
        {"type": "image_url", "image_url": {"url": image_url}, "role": "first_frame"}
    ],
    resolution="720p",
    ratio="16:9",
    duration=5,
    generate_audio=True,
)

task_id = task.id
print(f"任务ID: {task_id}")

# 轮询状态
while True:
    status = client.contents.generations.tasks.retrieve(task_id=task_id)
    if status.status == "succeeded":
        video_url = status.content.video_urls[0]
        break
    elif status.status == "failed":
        print(f"失败: {status.error_message}")
        break
    print(f"状态: {status.status}...")
    time.sleep(10)

# 下载视频
import httpx
video_data = httpx.get(video_url).content
with open("output.mp4", "wb") as f:
    f.write(video_data)
```

### 3. 视频逆向分析 — Ark SDK

```python
from volcenginesdkarkruntime import Ark
import os

client = Ark(api_key=os.getenv("ARK_API_KEY"))

# 上传视频文件
file_obj = client.files.create(
    file=open("reference.mp4", "rb"),
    purpose="user_data",
    preprocess_configs={"video": {"fps": 0.3}}  # 每秒0.3帧采样
)

print(f"文件ID: {file_obj.id}")

# 使用 responses API 分析
stream = client.responses.create(
    model="doubao-seed-2-0-lite-260215",
    input=[{
        "role": "user",
        "content": [
            {"type": "input_video", "file_id": file_obj.id},
            {"type": "input_text", "text": "逐帧分析运镜、主体、风格..."}
        ]
    }],
    stream=True,
)

for event in stream:
    print(event, end="")
```

---

## 错误处理

### 通用错误码

| HTTP 状态码 | 含义 | 处理方式 |
|------------|------|---------|
| 400 | 参数错误 | 检查请求体格式 |
| 401 | API Key 无效 | 检查环境变量 |
| 429 | 速率限制 | 等待后重试 |
| 500 | 服务端错误 | 重试（指数退避） |
| 503 | 模型过载 | 等待30秒后重试 |

### 重试策略

```python
import time

def with_retry(fn, max_retries=3, base_delay=5):
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            delay = base_delay * (2 ** attempt)
            print(f"重试 {attempt+1}/{max_retries}，等待 {delay}s... 错误: {e}")
            time.sleep(delay)
```

### 内容审核

如果提示词或生成的图片/视频触发了内容审核，API 会返回错误。
处理方式：
1. 修改提示词，去除可能敏感的描述
2. 避免暴力、色情、政治敏感内容
3. 体育类需注意：避免受伤画面、观众暴动等场景

---

## 成本参考

| 操作 | 模型 | 预估成本 |
|------|------|---------|
| 生图 | GPT-Image-2 | $0.03-0.08/张 |
| 图生视频 | Seedance 2.0 | $0.05-0.15/秒 |
| 视频分析 | 豆包视觉 | $0.01-0.05/次 |
| 生图(备选) | Seedream 5.0 | $0.02-0.05/张 |

> 以上为 ZenMux/Pay-As-You-Go 定价参考，实际以平台定价为准。
