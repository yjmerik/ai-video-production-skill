#!/usr/bin/env python3
"""
GPT-Image-2 + Seedance 2.0 视频制作 Pipeline v2

自动化脚本：场景描述 → 故事板规划 → 生图 → 图生视频
支持双Provider：ZenMux (推荐) / 原生直连 (OpenAI + 火山方舟)

用法:
    # 🚀 一键自动生成（推荐）
    python video_pipeline.py auto --scene "篮球扣篮直播镜头"
    python video_pipeline.py auto --scene "赛博朋克城市夜景" --style cinematic --duration 10
    python video_pipeline.py auto --scene "足球射门慢动作" --style sports --clips 3

    # 单步操作
    python video_pipeline.py text2video --prompt "..." --duration 5
    python video_pipeline.py image2video --image frame.png --prompt "..." --duration 5
    python video_pipeline.py generate-image --prompt "..."
    python video_pipeline.py analyze --video reference.mp4
    python video_pipeline.py full --prompt "..."
"""

import argparse
import json
import os
import sys
import time
import base64
import shutil
from pathlib import Path
from datetime import datetime


# ============================================================
# 输出目录管理
# ============================================================

def create_project_dir(base_dir=None):
    """创建项目输出目录"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    project_dir = Path(base_dir) / f"ai-video-{timestamp}" if base_dir else Path.home() / "Videos" / f"ai-video-{timestamp}"
    project_dir.mkdir(parents=True, exist_ok=True)
    (project_dir / "frames").mkdir(exist_ok=True)
    (project_dir / "clips").mkdir(exist_ok=True)
    return project_dir


# ============================================================
# 故事板自动规划器
# ============================================================

# 玩法关键词识别
SCENE_PATTERNS = {
    "sports": [
        r"(篮球|足球|网球|排球|棒球|游泳|田径|赛事|直播|比赛|扣篮|射门|进球|得分|NBA|FIFA|世界杯|奥运|sport|basketball|football|soccer|tennis|dunk|goal|score|match|game|broadcast)",
    ],
    "storyboard": [
        r"(故事|动画|短片|叙事|分镜|剧情|角色|冒险|童话|story|animation|narrative|cartoon|adventure|character|tale)",
    ],
    "game": [
        r"(游戏|RPG|FPS|MOBA|开放世界|实机|录屏|游戏画面|打怪|副本|game|gameplay|RPG|FPS|shooter|open.world|dungeon|quest)",
    ],
    "cinematic": [
        r"(电影|电影感|赛博朋克|科幻|未来|奇幻|夜景|城市|日落|海洋|森林|cinematic|cyberpunk|scifi|fantasy|sunset|ocean|forest|cityscape|night)",
    ],
}

# 风格 → 默认故事板模板
STYLE_TEMPLATES = {
    "sports": {
        "clip_count": 3,
        "aspect_ratio": "16:9",
        "duration_per_clip": 5,
        "image_prompt_prefix": "Live sports broadcast screenshot.",
        "video_prompt_prefix": "Professional broadcast camera footage.",
        "image_keywords": "shallow depth of field, broadcast quality, compressed, motion blur, ESPN style overlay",
        "video_keywords": "handheld micro-shake, autofocus breathing, broadcast fluidity",
    },
    "storyboard": {
        "clip_count": 4,
        "aspect_ratio": "16:9",
        "duration_per_clip": 5,
        "image_prompt_prefix": "Anime-style animation frame.",
        "video_prompt_prefix": "Smooth animation sequence.",
        "image_keywords": "consistent character design, cel-shaded, expressive, vibrant colors",
        "video_keywords": "smooth 24fps animation, fluid character motion",
    },
    "game": {
        "clip_count": 3,
        "aspect_ratio": "16:9",
        "duration_per_clip": 5,
        "image_prompt_prefix": "Actual gameplay screenshot.",
        "video_prompt_prefix": "Raw gameplay footage.",
        "image_keywords": "game UI visible, health bar, minimap, skill cooldown, 60fps, Unreal Engine quality",
        "video_keywords": "smooth 60fps gameplay, responsive controls, weapon sway, UI static",
    },
    "cinematic": {
        "clip_count": 3,
        "aspect_ratio": "16:9",
        "duration_per_clip": 8,
        "image_prompt_prefix": "Cinematic film frame.",
        "video_prompt_prefix": "Cinematic camera movement.",
        "image_keywords": "anamorphic lens, shallow depth of field, film grain, dramatic lighting, 4K",
        "video_keywords": "slow deliberate camera movement, cinematic aspect ratio, film grain",
    },
}

# 分镜类型预设
SHOT_TYPES = {
    "sports": [
        {"shot": "wide establishing shot", "camera": "camera slowly pushes in from wide angle", "action": "establishing the scene and arena atmosphere"},
        {"shot": "medium tracking shot", "camera": "camera tracks the subject from sideline", "action": "following the main action in progress"},
        {"shot": "close-up slow motion", "camera": "camera zooms into the key moment in slow motion", "action": "capturing the decisive moment in detail"},
    ],
    "storyboard": [
        {"shot": "opening establishing frame", "camera": "slow pan across the environment", "action": "setting the scene and introducing the world"},
        {"shot": "character introduction", "camera": "medium shot introducing the main character", "action": "character appears and begins their journey"},
        {"shot": "rising action", "camera": "dynamic angle following the conflict", "action": "the main challenge or adventure unfolds"},
        {"shot": "resolution", "camera": "pull back to wide shot", "action": "the story concludes with final moment"},
    ],
    "game": [
        {"shot": "gameplay menu", "camera": "UI navigation animation", "action": "character selection or menu interaction"},
        {"shot": "exploration gameplay", "camera": "third-person following camera", "action": "character explores the game world"},
        {"shot": "combat action", "camera": "dynamic combat camera", "action": "character engages in combat with abilities"},
    ],
    "cinematic": [
        {"shot": "wide establishing shot", "camera": "slow drone-like forward movement", "action": "revealing the grand landscape or cityscape"},
        {"shot": "atmospheric detail shot", "camera": "slow tracking through details", "action": "immersing in the mood and texture of the scene"},
        {"shot": "hero moment", "camera": "slow orbit around the subject", "action": "the defining image of the scene"},
    ],
}


def detect_scene_type(scene_desc):
    """根据场景描述识别玩法类型"""
    import re
    scene_lower = scene_desc.lower()
    best_type = "cinematic"  # default
    best_score = 0

    for scene_type, patterns in SCENE_PATTERNS.items():
        score = sum(1 for p in patterns if re.search(p, scene_lower))
        if score > best_score:
            best_score = score
            best_type = scene_type

    return best_type


def generate_storyboard(scene_desc, scene_type=None, clip_count=None):
    """
    根据场景描述自动生成故事板。
    返回 list of dicts, 每个 dict 是一个分镜的完整提示词。
    """
    if not scene_type:
        scene_type = detect_scene_type(scene_desc)

    template = STYLE_TEMPLATES.get(scene_type, STYLE_TEMPLATES["cinematic"])
    shots = SHOT_TYPES.get(scene_type, SHOT_TYPES["cinematic"])

    if clip_count:
        shots = shots[:clip_count]

    storyboard = []
    for i, shot in enumerate(shots):
        image_prompt = (
            f"{template['image_prompt_prefix']} "
            f"{shot['shot']}. {scene_desc}. "
            f"{shot['action']}. "
            f"{template['image_keywords']}. "
            f"Frame {i+1} of {len(shots)}."
        )

        video_prompt = (
            f"{shot['action']}. "
            f"{scene_desc}. "
            f"{shot['camera']}. "
            f"{template['video_keywords']}. "
            f"Clip {i+1} of {len(shots)}."
        )

        storyboard.append({
            "clip_index": i + 1,
            "total_clips": len(shots),
            "shot_type": shot["shot"],
            "camera": shot["camera"],
            "action": shot["action"],
            "image_prompt": image_prompt.strip(),
            "video_prompt": video_prompt.strip(),
            "duration": template["duration_per_clip"],
            "aspect_ratio": template["aspect_ratio"],
        })

    return storyboard, scene_type


# ============================================================
# Provider Detection
# ============================================================

def get_provider():
    """自动检测可用 Provider"""
    if os.environ.get("ZENMUX_API_KEY"):
        return "zenmux"
    elif os.environ.get("OPENAI_API_KEY") and os.environ.get("ARK_API_KEY"):
        return "native"
    else:
        print("❌ 缺少 API Key!")
        print("  Provider A (ZenMux): 设置 ZENMUX_API_KEY")
        print("  Provider B (原生): 设置 OPENAI_API_KEY + ARK_API_KEY")
        sys.exit(1)


# ============================================================
# Provider A: ZenMux (Google GenAI SDK)
# ============================================================

class ZenMuxProvider:
    """ZenMux 统一协议 Provider，使用 Google GenAI SDK"""

    def __init__(self):
        from google import genai
        from google.genai import types

        self.types = types
        self.client = genai.Client(
            api_key=os.environ["ZENMUX_API_KEY"],
            vertexai=True,
            http_options=types.HttpOptions(
                api_version="v1",
                base_url="https://zenmux.ai/api/vertex-ai"
            )
        )
        print("✅ ZenMux Provider 已初始化")

    def generate_image(self, prompt, size="1536x1024", quality="high", n=1,
                       output_path=None, reference_image=None):
        """生成图片"""
        print(f"🎨 生成图片: {prompt[:80]}...")

        if reference_image:
            resp = self.client.models.edit_image(
                model="openai/gpt-image-2",
                prompt=prompt,
                reference_images=[
                    self.types.RawReferenceImage(
                        reference_id=1, reference_image=reference_image
                    )
                ],
                config=self.types.EditImageConfig(
                    number_of_images=n,
                    http_options=self.types.HttpOptions(
                        extra_body={"imageSize": size, "quality": quality}
                    )
                )
            )
            images = [img.image for img in resp.generated_images]
        else:
            resp = self.client.models.generate_images(
                model="openai/gpt-image-2",
                prompt=prompt,
                config=self.types.GenerateImagesConfig(
                    number_of_images=n,
                    http_options=self.types.HttpOptions(
                        extra_body={"imageSize": size, "quality": quality}
                    )
                )
            )
            images = [img.image for img in resp.generated_images]

        saved_paths = []
        for i, img in enumerate(images):
            path = output_path or f"frame_{i+1:03d}.png"
            img.save(path)
            saved_paths.append(path)
            print(f"  ✅ 已保存: {path}")

        return images, saved_paths

    def generate_video(self, prompt, image_bytes=None, image_mime="image/png",
                       aspect_ratio="16:9", resolution="720p", duration=5,
                       generate_audio=True, output_path=None, poll_interval=15):
        """生成视频（异步）"""
        print(f"🎬 提交视频任务: {prompt[:80]}...")

        kwargs = {
            "model": "bytedance/doubao-seedance-2.0",
            "prompt": prompt,
            "config": self.types.GenerateVideosConfig(
                aspectRatio=aspect_ratio,
                resolution=resolution,
                durationSeconds=duration,
                generateAudio=generate_audio,
            )
        }

        if image_bytes:
            kwargs["image"] = self.types.Image(
                image_bytes=image_bytes, mime_type=image_mime
            )

        operation = self.client.models.generate_videos(**kwargs)
        print(f"  📋 任务已提交: {operation.name}")

        start_time = time.time()
        while not operation.done:
            elapsed = int(time.time() - start_time)
            print(f"  ⏳ 生成中... ({elapsed}s)")
            time.sleep(poll_interval)
            operation = self.client.operations.get(operation)

        elapsed = int(time.time() - start_time)

        if operation.error:
            print(f"  ❌ 生成失败: {operation.error}")
            return None

        if operation.response and operation.response.generated_videos:
            video = operation.response.generated_videos[0]
            path = output_path or f"output_{int(time.time())}.mp4"
            with open(path, "wb") as f:
                f.write(video.video.video_bytes)
            size_mb = len(video.video.video_bytes) / 1024 / 1024
            print(f"  ✅ 视频已保存: {path} ({size_mb:.1f}MB, {elapsed}s)")
            return path

        print("  ❌ 未获取到视频数据")
        return None

    def analyze_video(self, video_path, analysis_prompt=None):
        """视频逆向分析"""
        if not analysis_prompt:
            analysis_prompt = """请逐帧分析这个视频，输出结构化描述：
1. 运镜方式 2. 主体运动 3. 画面风格 4. 时间节奏 5. 音频特征
最后给出一段可以直接用于 Seedance 2.0 的提示词（≤2000字）。"""

        print(f"🔍 分析视频: {video_path}")
        with open(video_path, "rb") as f:
            video_bytes = f.read()

        resp = self.client.models.generate_content(
            model="bytedance/doubao-seed-2.0-pro",
            contents=[
                self.types.Part.from_bytes(data=video_bytes, mime_type="video/mp4"),
                analysis_prompt,
            ]
        )
        print("  ✅ 分析完成")
        return resp.text


# ============================================================
# Provider B: Native (OpenAI + Volcengine Ark)
# ============================================================

class NativeProvider:
    """原生直连 Provider：OpenAI SDK + 火山方舟 Ark SDK
    ⚠️ 需要 volcengine-python-sdk，如未安装请先:
        pip install 'volcengine-python-sdk[ark]'
    """

    def __init__(self):
        from openai import OpenAI
        try:
            from volcenginesdkarkruntime import Ark
        except ImportError:
            print("❌ 缺少 volcengine-python-sdk! 请运行:")
            print("  pip install 'volcengine-python-sdk[ark]'")
            sys.exit(1)

        self.openai = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        self.ark = Ark(api_key=os.environ["ARK_API_KEY"])
        print("✅ Native Provider 已初始化 (OpenAI + Ark)")

    def generate_image(self, prompt, size="1536x1024", quality="high", n=1,
                       output_path=None, reference_image=None):
        """生成图片"""
        print(f"🎨 生成图片: {prompt[:80]}...")

        if reference_image:
            resp = self.openai.images.edit(
                model="gpt-image-2", prompt=prompt,
                image=reference_image, size=size, quality=quality, n=n,
            )
        else:
            resp = self.openai.images.generate(
                model="gpt-image-2", prompt=prompt,
                size=size, quality=quality, n=n,
            )

        saved_paths = []
        for i, img_data in enumerate(resp.data):
            path = output_path or f"frame_{i+1:03d}.png"
            if hasattr(img_data, 'b64_json') and img_data.b64_json:
                with open(path, "wb") as f:
                    f.write(base64.b64decode(img_data.b64_json))
            elif hasattr(img_data, 'url') and img_data.url:
                import httpx
                r = httpx.get(img_data.url)
                with open(path, "wb") as f:
                    f.write(r.content)
            saved_paths.append(path)
            print(f"  ✅ 已保存: {path}")

        return None, saved_paths

    def generate_video(self, prompt, image_path=None, image_bytes=None,
                       aspect_ratio="16:9", resolution="720p", duration=5,
                       generate_audio=True, output_path=None, poll_interval=10):
        """生成视频（异步）"""
        print(f"🎬 提交视频任务: {prompt[:80]}...")

        content = [{"type": "text", "text": prompt}]

        if image_path:
            content.append({
                "type": "image_url",
                "image_url": {"url": f"file://{image_path}"},
                "role": "first_frame"
            })
        elif image_bytes:
            b64 = base64.b64encode(image_bytes).decode()
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{b64}"},
                "role": "first_frame"
            })

        task = self.ark.contents.generations.tasks.create(
            model="doubao-seedance-2-0-260128",
            content=content,
            resolution=resolution,
            ratio=aspect_ratio,
            duration=duration,
            generate_audio=generate_audio,
        )

        task_id = task.id
        print(f"  📋 任务ID: {task_id}")

        start_time = time.time()
        while True:
            status = self.ark.contents.generations.tasks.retrieve(task_id=task_id)
            elapsed = int(time.time() - start_time)

            if status.status == "succeeded":
                video_url = status.content.video_urls[0]
                import httpx
                video_data = httpx.get(video_url).content
                path = output_path or f"output_{int(time.time())}.mp4"
                with open(path, "wb") as f:
                    f.write(video_data)
                size_mb = len(video_data) / 1024 / 1024
                print(f"  ✅ 视频已保存: {path} ({size_mb:.1f}MB, {elapsed}s)")
                return path
            elif status.status == "failed":
                print(f"  ❌ 生成失败: {status.error_message}")
                return None

            print(f"  ⏳ 状态: {status.status} ({elapsed}s)")
            time.sleep(poll_interval)

    def analyze_video(self, video_path, analysis_prompt=None):
        """视频逆向分析"""
        if not analysis_prompt:
            analysis_prompt = "逐帧分析视频运镜、主体、风格，给出Seedance提示词建议。"

        print(f"🔍 分析视频: {video_path}")

        file_obj = self.ark.files.create(
            file=open(video_path, "rb"),
            purpose="user_data",
            preprocess_configs={"video": {"fps": 0.3}}
        )
        print(f"  📁 文件已上传: {file_obj.id}")

        stream = self.ark.responses.create(
            model="doubao-seed-2-0-lite-260215",
            input=[{
                "role": "user",
                "content": [
                    {"type": "input_video", "file_id": file_obj.id},
                    {"type": "input_text", "text": analysis_prompt}
                ]
            }],
            stream=True,
        )

        result = ""
        for event in stream:
            if hasattr(event, 'text'):
                result += event.text

        print("  ✅ 分析完成")
        return result


# ============================================================
# Provider Factory
# ============================================================

def create_provider():
    """创建 Provider 实例"""
    provider_name = get_provider()
    if provider_name == "zenmux":
        return ZenMuxProvider()
    else:
        return NativeProvider()


# ============================================================
# 自动故事板 → 视频命令
# ============================================================

def cmd_auto(args):
    """
    🚀 一键自动生成：场景描述 → 故事板 → 起始帧 → 视频
    
    这是核心命令。用户只需输入场景描述，
    自动规划分镜、生成图片、生成视频。
    """
    scene = args.scene
    scene_type = args.style if args.style != "auto" else None
    clip_count = args.clips
    resolution = args.resolution
    generate_audio = not args.no_audio

    # ---- Step 1: 自动规划故事板 ----
    print("\n" + "=" * 60)
    print("📋 Step 1: 自动规划故事板")
    print("=" * 60)

    storyboard, detected_type = generate_storyboard(
        scene, scene_type=scene_type, clip_count=clip_count
    )

    print(f"\n🎨 检测到风格: {detected_type}")
    print(f"📝 规划分镜数: {len(storyboard)}")
    print()

    for clip in storyboard:
        print(f"  分镜 {clip['clip_index']}/{clip['total_clips']}: {clip['shot_type']}")
        print(f"    运镜: {clip['camera']}")
        print(f"    动作: {clip['action']}")
        print(f"    时长: {clip['duration']}s")
        print()

    # ---- 创建项目目录 ----
    project_dir = create_project_dir(args.output_dir)
    print(f"📁 项目目录: {project_dir}")

    # 保存故事板
    storyboard_path = project_dir / "storyboard.json"
    with open(storyboard_path, "w", encoding="utf-8") as f:
        json.dump({
            "scene": scene,
            "type": detected_type,
            "timestamp": datetime.now().isoformat(),
            "clips": storyboard,
        }, f, indent=2, ensure_ascii=False)
    print(f"  ✅ 故事板已保存: {storyboard_path}")

    # ---- Step 2: 生成分镜起始帧 ----
    print("\n" + "=" * 60)
    print("🖼️  Step 2: 生成分镜起始帧")
    print("=" * 60)

    provider = create_provider()

    frame_paths = []
    for clip in storyboard:
        idx = clip["clip_index"]
        frame_path = str(project_dir / "frames" / f"frame_{idx:03d}.png")

        print(f"\n--- 分镜 {idx}/{clip['total_clips']}: {clip['shot_type']} ---")

        images, paths = provider.generate_image(
            prompt=clip["image_prompt"],
            size=f"1536x1024" if clip["aspect_ratio"] == "16:9" else "1024x1536",
            quality="high",
            output_path=frame_path,
        )

        if paths:
            frame_paths.append(paths[0])
        else:
            print(f"  ⚠️ 分镜 {idx} 图片生成失败，跳过")

    if not frame_paths:
        print("\n❌ 所有图片生成失败，无法继续")
        return None

    print(f"\n✅ 成功生成 {len(frame_paths)}/{len(storyboard)} 张起始帧")

    # ---- Step 3: 批量生成视频 ----
    print("\n" + "=" * 60)
    print("🎬 Step 3: 批量生成视频片段")
    print("=" * 60)

    video_paths = []
    for clip, frame_path in zip(storyboard, frame_paths):
        idx = clip["clip_index"]
        clip_path = str(project_dir / "clips" / f"clip_{idx:03d}.mp4")

        print(f"\n--- 分镜 {idx}/{clip['total_clips']} ---")

        # 读取起始帧
        with open(frame_path, "rb") as f:
            img_bytes = f.read()

        video_path = provider.generate_video(
            prompt=clip["video_prompt"],
            image_bytes=img_bytes,
            aspect_ratio=clip["aspect_ratio"],
            resolution=resolution,
            duration=clip["duration"],
            generate_audio=generate_audio,
            output_path=clip_path,
        )

        if video_path:
            video_paths.append(video_path)
        else:
            print(f"  ⚠️ 分镜 {idx} 视频生成失败")

    # ---- Step 4: 输出汇总 ----
    print("\n" + "=" * 60)
    print("📊 输出汇总")
    print("=" * 60)

    print(f"📁 项目目录: {project_dir}")
    print(f"🖼️  起始帧: {len(frame_paths)} 张")
    print(f"🎬 视频片段: {len(video_paths)} 个")

    for vp in video_paths:
        size_mb = os.path.getsize(vp) / 1024 / 1024
        print(f"  📹 {os.path.basename(vp)} ({size_mb:.1f}MB)")

    # 保存完整记录
    record = {
        "scene": scene,
        "type": detected_type,
        "timestamp": datetime.now().isoformat(),
        "storyboard": storyboard,
        "frames": frame_paths,
        "videos": video_paths,
    }
    record_path = project_dir / "prompts.json"
    with open(record_path, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2, ensure_ascii=False)
    print(f"\n📋 完整记录: {record_path}")

    # 可选：ffmpeg 拼接
    if len(video_paths) > 1 and shutil.which("ffmpeg"):
        print("\n🔗 检测到 ffmpeg，尝试拼接视频...")
        concat_path = project_dir / "concat_list.txt"
        with open(concat_path, "w") as f:
            for vp in video_paths:
                f.write(f"file '{os.path.abspath(vp)}'\n")

        final_path = str(project_dir / "final.mp4")
        ret = os.system(f"ffmpeg -y -f concat -safe 0 -i {concat_path} -c copy {final_path} 2>/dev/null")
        if ret == 0 and os.path.exists(final_path):
            size_mb = os.path.getsize(final_path) / 1024 / 1024
            print(f"  ✅ 拼接完成: final.mp4 ({size_mb:.1f}MB)")
        else:
            print("  ⚠️ 拼接失败，但单片段已保存")
    elif len(video_paths) == 1:
        print("\n🎉 单片段视频已完成!")

    print(f"\n🎉 全部完成! 项目目录: {project_dir}")
    return str(project_dir)


# ============================================================
# 其他命令（单步操作）
# ============================================================

def cmd_text2video(args):
    provider = create_provider()
    return provider.generate_video(
        prompt=args.prompt,
        aspect_ratio=args.ratio,
        resolution=args.resolution,
        duration=args.duration,
        generate_audio=not args.no_audio,
        output_path=args.output,
    )


def cmd_image2video(args):
    provider = create_provider()
    with open(args.image, "rb") as f:
        img_bytes = f.read()
    return provider.generate_video(
        prompt=args.prompt,
        image_bytes=img_bytes,
        aspect_ratio=args.ratio,
        resolution=args.resolution,
        duration=args.duration,
        generate_audio=not args.no_audio,
        output_path=args.output,
    )


def cmd_generate_image(args):
    provider = create_provider()
    _, paths = provider.generate_image(
        prompt=args.prompt,
        size=args.size,
        quality=args.quality,
        output_path=args.output,
    )
    return paths


def cmd_analyze(args):
    provider = create_provider()
    result = provider.analyze_video(
        video_path=args.video,
        analysis_prompt=args.analysis_prompt,
    )
    print("\n" + "=" * 60)
    print(result)
    print("=" * 60)

    output = args.output or f"analysis_{int(time.time())}.txt"
    with open(output, "w") as f:
        f.write(result)
    print(f"\n分析结果已保存: {output}")
    return output


def cmd_full(args):
    provider = create_provider()
    images, paths = provider.generate_image(
        prompt=args.image_prompt or args.prompt,
        size=args.size,
        quality=args.quality,
    )
    if not paths:
        print("❌ 图片生成失败")
        return None

    with open(paths[0], "rb") as f:
        img_bytes = f.read()

    return provider.generate_video(
        prompt=args.prompt,
        image_bytes=img_bytes,
        aspect_ratio=args.ratio,
        resolution=args.resolution,
        duration=args.duration,
        generate_audio=not args.no_audio,
        output_path=args.output,
    )


# ============================================================
# CLI Entry Point
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description="GPT-Image-2 + Seedance 2.0 视频制作 Pipeline v2"
    )
    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # 🚀 auto — 一键自动生成
    p = subparsers.add_parser("auto",
        help="🚀 一键自动生成：场景描述 → 故事板 → 起始帧 → 视频")
    p.add_argument("--scene", "-s", required=True,
        help="场景描述（如：篮球扣篮直播镜头、赛博朋克城市夜景）")
    p.add_argument("--style", default="auto",
        choices=["auto", "sports", "storyboard", "game", "cinematic"],
        help="风格类型（auto=自动检测）")
    p.add_argument("--clips", "-n", type=int, default=None,
        help="分镜数量（默认由风格决定）")
    p.add_argument("--duration", "-d", type=int, default=None,
        help="每段时长(秒)（默认由风格决定）")
    p.add_argument("--resolution", "-r", default="720p",
        choices=["720p", "1080p"], help="分辨率")
    p.add_argument("--no-audio", action="store_true", help="不生成音频")
    p.add_argument("--output-dir", help="输出目录（默认 ~/Videos/ai-video-{timestamp}/）")

    # text2video
    p = subparsers.add_parser("text2video", help="纯文生视频")
    p.add_argument("--prompt", required=True, help="视频描述")
    p.add_argument("--duration", type=int, default=5, help="时长(秒)")
    p.add_argument("--resolution", default="720p", help="分辨率")
    p.add_argument("--ratio", default="16:9", help="宽高比")
    p.add_argument("--no-audio", action="store_true", help="不生成音频")
    p.add_argument("--output", help="输出文件路径")

    # image2video
    p = subparsers.add_parser("image2video", help="图生视频")
    p.add_argument("--image", required=True, help="起始帧图片路径")
    p.add_argument("--prompt", required=True, help="视频描述")
    p.add_argument("--duration", type=int, default=5, help="时长(秒)")
    p.add_argument("--resolution", default="720p", help="分辨率")
    p.add_argument("--ratio", default="16:9", help="宽高比")
    p.add_argument("--no-audio", action="store_true", help="不生成音频")
    p.add_argument("--output", help="输出文件路径")

    # generate-image
    p = subparsers.add_parser("generate-image", help="生成起始帧图片")
    p.add_argument("--prompt", required=True, help="图片描述")
    p.add_argument("--size", default="1536x1024", help="图片尺寸")
    p.add_argument("--quality", default="high", help="质量")
    p.add_argument("--output", help="输出文件路径")

    # analyze
    p = subparsers.add_parser("analyze", help="视频逆向分析")
    p.add_argument("--video", required=True, help="视频文件路径")
    p.add_argument("--analysis-prompt", help="自定义分析提示词")
    p.add_argument("--output", help="输出文件路径")

    # full
    p = subparsers.add_parser("full", help="完整流程：生图+生视频")
    p.add_argument("--prompt", required=True, help="视频描述")
    p.add_argument("--image-prompt", help="图片描述(默认与视频描述相同)")
    p.add_argument("--size", default="1536x1024", help="图片尺寸")
    p.add_argument("--quality", default="high", help="图片质量")
    p.add_argument("--duration", type=int, default=5, help="时长(秒)")
    p.add_argument("--resolution", default="720p", help="分辨率")
    p.add_argument("--ratio", default="16:9", help="宽高比")
    p.add_argument("--no-audio", action="store_true", help="不生成音频")
    p.add_argument("--output", help="视频输出路径")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    commands = {
        "auto": cmd_auto,
        "text2video": cmd_text2video,
        "image2video": cmd_image2video,
        "generate-image": cmd_generate_image,
        "analyze": cmd_analyze,
        "full": cmd_full,
    }

    result = commands[args.command](args)
    if result:
        print(f"\n🎉 完成! 输出: {result}")


if __name__ == "__main__":
    main()
