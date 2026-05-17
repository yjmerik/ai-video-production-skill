#!/usr/bin/env python3
"""
Post-Production Pipeline for AI Video
工业级后期制作：xfade 转场 + Edge TTS 旁白 + 背景音乐混合

Usage:
    python post_production.py \
        --project-dir /tmp/ai-video-myproject \
        --narrations '{"1": "欢迎来到...", "2": "漫步于...", "3": "在无边泳池..."}' \
        --bg-music background.mp3 \
        --voice zh-CN-YunxiNeural \
        --transition fade \
        --transition-duration 0.5

    # 如果已有旁白音频文件
    python post_production.py \
        --project-dir /tmp/ai-video-myproject \
        --narration-dir ./narrations \
        --transition dissolve
"""

import argparse
import asyncio
import json
import os
import subprocess
import sys
import shutil
import tempfile
from pathlib import Path


def get_duration(path):
    """获取媒体文件时长（秒）"""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, timeout=10
    )
    return float(r.stdout.strip())


def get_video_info(path):
    """获取视频详细信息"""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,r_frame_rate,codec_name",
         "-show_entries", "format=duration",
         "-of", "json", str(path)],
        capture_output=True, text=True, timeout=10
    )
    return json.loads(r.stdout)


def generate_narration(text, output_path, voice="zh-CN-YunxiNeural", rate="+0%"):
    """使用 Edge TTS 生成旁白音频"""
    cmd = [
        "edge-tts",
        "--voice", voice,
        "--text", text,
        "--rate", rate,
        "--write-media", str(output_path)
    ]
    subprocess.run(cmd, check=True, capture_output=True, timeout=30)
    return get_duration(output_path)


async def generate_narration_async(text, output_path, voice="zh-CN-YunxiNeural"):
    """异步生成旁白（批量时更快）"""
    import edge_tts
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(str(output_path))
    return get_duration(output_path)


def adjust_narration_duration(input_path, output_path, target_duration):
    """调整旁白时长以匹配视频片段"""
    actual = get_duration(input_path)

    if actual <= target_duration:
        # 旁白较短，补静音到目标时长
        cmd = [
            "ffmpeg", "-y", "-i", str(input_path),
            "-af", f"apad=whole_dur={target_duration}",
            "-c:a", "aac", "-b:a", "192k",
            str(output_path)
        ]
    else:
        # 旁白过长，加速
        tempo = actual / target_duration
        tempo = min(tempo, 2.0)  # atempo 上限 2.0
        if tempo > 1.5:
            # 需要链式 atempo（每个上限 2.0）
            chain = []
            remaining = tempo
            while remaining > 1.0:
                t = min(remaining, 2.0)
                chain.append(f"atempo={t:.3f}")
                remaining /= t
            filter_str = ",".join(chain)
        else:
            filter_str = f"atempo={tempo:.3f}"

        cmd = [
            "ffmpeg", "-y", "-i", str(input_path),
            "-af", filter_str,
            "-t", str(target_duration),
            "-c:a", "aac", "-b:a", "192k",
            str(output_path)
        ]

    subprocess.run(cmd, check=True, capture_output=True, timeout=30)
    return get_duration(output_path)


def merge_clips_xfade(clips, output_path, transition="fade", transition_dur=0.5):
    """
    使用 ffmpeg xfade 滤镜合并视频片段（带转场效果）

    Args:
        clips: 视频片段路径列表
        output_path: 输出文件路径
        transition: 转场类型 (fade, slideleft, dissolve, etc.)
        transition_dur: 转场时长（秒）
    """
    if len(clips) < 2:
        # 单片段直接复制
        shutil.copy2(clips[0], output_path)
        return

    durations = [get_duration(c) for c in clips]

    # 构建 ffmpeg 命令
    inputs = []
    for c in clips:
        inputs.extend(["-i", str(c)])

    # 构建 xfade filter chain
    filter_parts = []
    prev_label = "0:v"

    for i in range(len(clips) - 1):
        # offset = 前面所有片段的总时长 - 已使用的转场时间
        offset = sum(durations[:i+1]) - ((i + 1) * transition_dur)

        if i < len(clips) - 2:
            out_label = f"v{i}"
        else:
            out_label = "vout"

        filter_parts.append(
            f"[{prev_label}][{i+1}:v]xfade=transition={transition}:"
            f"duration={transition_dur}:offset={offset:.3f}[{out_label}]"
        )
        prev_label = out_label

    filter_complex = "; ".join(filter_parts)

    cmd = ["ffmpeg", "-y"] + inputs + [
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-an",  # 无音频，后续单独添加
        str(output_path)
    ]

    print(f"  🔧 合并 {len(clips)} 个片段（{transition} 转场, {transition_dur}s）...")
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

    if result.returncode != 0:
        print(f"  ❌ xfade 失败: {result.stderr[-200:]}")
        print("  ⚠️ 降级为简单 concat...")
        # Fallback: simple concat
        concat_file = Path(output_path).parent / "concat_fallback.txt"
        with open(concat_file, "w") as f:
            for c in clips:
                f.write(f"file '{os.path.abspath(c)}'\n")
        cmd2 = ["ffmpeg", "-y", "-f", "concat", "-safe", "0",
                 "-i", str(concat_file), "-c", "copy", "-an", str(output_path)]
        subprocess.run(cmd2, check=True, capture_output=True, timeout=60)

    return get_duration(output_path)


def mix_audio(narration_path, bg_music_path, output_path, total_duration,
              narration_vol=1.0, bg_vol=0.15, fade_out=2.0):
    """
    混合旁白和背景音乐

    Args:
        narration_path: 旁白音轨路径
        bg_music_path: 背景音乐路径（None 则只用旁白）
        output_path: 输出音频路径
        total_duration: 总时长
        narration_vol: 旁白音量 (0.0~1.0)
        bg_vol: 背景音乐音量 (0.0~1.0)
        fade_out: 结尾淡出时长
    """
    inputs = ["-i", str(narration_path)]

    if bg_music_path and os.path.exists(bg_music_path):
        inputs.extend(["-i", str(bg_music_path)])

        fade_start = max(0, total_duration - fade_out)
        filter_complex = (
            f"[1:a]volume={bg_vol},atrim=0:{total_duration},"
            f"afade=t=out:st={fade_start:.1f}:d={fade_out}[bg];"
            f"[0:a]volume={narration_vol}[nar];"
            f"[nar][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]"
        )
    else:
        filter_complex = (
            f"[0:a]volume={narration_vol},"
            f"afade=t=out:st={max(0, total_duration - fade_out):.1f}:d={fade_out}[aout]"
        )

    cmd = ["ffmpeg", "-y"] + inputs + [
        "-filter_complex", filter_complex,
        "-map", "[aout]",
        "-c:a", "aac", "-b:a", "192k",
        "-t", str(total_duration),
        str(output_path)
    ]

    subprocess.run(cmd, check=True, capture_output=True, timeout=60)


def combine_video_audio(video_path, audio_path, output_path):
    """合并视频和音频"""
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-i", str(audio_path),
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        str(output_path)
    ]
    subprocess.run(cmd, check=True, capture_output=True, timeout=120)


def auto_narration_scripts(storyboard_path):
    """
    根据故事板自动生成旁白文案
    返回 dict: {clip_index: narration_text}
    """
    with open(storyboard_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    clips = data.get("clips", [])
    scene = data.get("scene", "")
    scene_type = data.get("type", "cinematic")

    narrations = {}
    for clip in clips:
        idx = clip["clip_index"]
        action = clip.get("action", "")
        shot = clip.get("shot_type", "")

        # 根据场景类型生成不同风格的旁白
        if scene_type == "sports":
            template = f"精彩瞬间！{action}，让我们拭目以待。"
        elif scene_type == "storyboard":
            template = f"{action}。故事在这里缓缓展开。"
        elif scene_type == "game":
            template = f"{action}。精彩的操作让人目不暇接。"
        else:  # cinematic
            template = f"{action}。"
            if idx == 1:
                template = f"在这个{scene}的世界里，{action}。"
            elif idx == len(clips):
                template = f"最终，{action}。这一切，构成了一幅完美的画面。"
            else:
                template = f"镜头流转，{action}。每一帧都值得铭记。"

        narrations[str(idx)] = template

    return narrations


def run_post_production(project_dir, narrations=None, narration_dir=None,
                        bg_music=None, voice="zh-CN-YunxiNeural",
                        transition="fade", transition_dur=0.5,
                        bg_vol=0.15):
    """
    工业级后期制作主流程

    Args:
        project_dir: 项目目录
        narrations: dict {clip_index: narration_text} 或 None（自动生成）
        narration_dir: 已有旁白音频目录（优先于文字生成）
        bg_music: 背景音乐路径
        voice: Edge TTS 语音名称
        transition: xfade 转场类型
        transition_dur: 转场时长
        bg_vol: 背景音乐音量
    """
    project = Path(project_dir)

    # 查找视频片段
    clips_dir = project / "videos" if (project / "videos").exists() else project / "clips"
    clip_files = sorted(clips_dir.glob("clip_*.mp4"))
    # 排除已有的合并文件
    clip_files = [f for f in clip_files if "full" not in f.name and "merged" not in f.name and "graded" not in f.name]

    if not clip_files:
        print("❌ 未找到视频片段")
        return None

    print(f"🎬 找到 {len(clip_files)} 个视频片段:")
    for f in clip_files:
        dur = get_duration(f)
        print(f"  {f.name}: {dur:.2f}s")

    clip_durations = {f: get_duration(f) for f in clip_files}

    # ====== Step 1: 生成/准备旁白 ======
    print("\n" + "=" * 60)
    print("🎙️ Step 1: 准备旁白音频")
    print("=" * 60)

    narration_dir_path = project / "narrations"
    narration_dir_path.mkdir(exist_ok=True)

    narration_files = {}

    if narration_dir and os.path.exists(narration_dir):
        # 使用已有旁白文件
        print("  📂 使用已有旁白文件")
        for f in sorted(Path(narration_dir).glob("narration_*.mp3")):
            idx = f.stem.split("_")[1]
            narration_files[idx] = f
    else:
        # 生成旁白
        if narrations is None:
            # 尝试从 prompts.json 加载
            prompts_path = project / "prompts.json"
            storyboard_path = project / "storyboard.json"
            if storyboard_path.exists():
                narrations = auto_narration_scripts(str(storyboard_path))
            elif prompts_path.exists():
                with open(prompts_path) as f:
                    data = json.load(f)
                clips_data = data.get("clips", [])
                narrations = {}
                for c in clips_data:
                    narrations[str(c["clip_index"])] = c.get("action", "")
            else:
                print("  ⚠️ 无故事板数据，跳过旁白生成")
                narrations = {}

        print(f"  🎙️ 生成 {len(narrations)} 段旁白（语音: {voice}）")
        for idx, text in narrations.items():
            out_path = narration_dir_path / f"narration_{idx}.mp3"
            print(f"    分镜 {idx}: {text[:40]}...")
            generate_narration(text, out_path, voice=voice)
            narration_files[idx] = out_path

    # 调整旁白时长匹配视频
    print("  ⚙️ 调整旁白时长以匹配视频...")
    adjusted_files = []
    for i, clip_file in enumerate(clip_files):
        idx = str(i + 1)
        target_dur = clip_durations[clip_file]

        if idx in narration_files:
            raw_path = narration_files[idx]
            adj_path = narration_dir_path / f"narration_{idx}_adj.m4a"
            adjust_narration_duration(raw_path, adj_path, target_dur)
            adjusted_files.append(adj_path)
            adj_dur = get_duration(adj_path)
            print(f"    分镜 {idx}: 旁白 {adj_dur:.2f}s → 匹配视频 {target_dur:.2f}s")
        else:
            # 无旁白，生成静音
            silent_path = narration_dir_path / f"narration_{idx}_silent.m4a"
            cmd = ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                   "-t", str(target_dur), "-c:a", "aac", "-b:a", "192k", str(silent_path)]
            subprocess.run(cmd, capture_output=True, timeout=15)
            adjusted_files.append(silent_path)

    # 拼接所有旁白为一条完整音轨
    narration_concat = project / "narration_full.m4a"
    concat_list = project / "narration_concat.txt"
    with open(concat_list, "w") as f:
        for af in adjusted_files:
            f.write(f"file '{os.path.abspath(af)}'\n")

    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0",
           "-i", str(concat_list), "-c:a", "aac", "-b:a", "192k", str(narration_concat)]
    subprocess.run(cmd, check=True, capture_output=True, timeout=30)
    narration_dur = get_duration(narration_concat)
    print(f"  ✅ 完整旁白音轨: {narration_dur:.2f}s")

    # ====== Step 2: xfade 转场合并视频 ======
    print("\n" + "=" * 60)
    print("🎬 Step 2: xfade 转场合并视频")
    print("=" * 60)

    merged_silent = project / "videos" / "merged_silent.mp4"
    video_dur = merge_clips_xfade(
        clip_files, merged_silent,
        transition=transition, transition_dur=transition_dur
    )
    print(f"  ✅ 合并完成: {video_dur:.2f}s")

    # ====== Step 3: 混合音频 ======
    print("\n" + "=" * 60)
    print("🎵 Step 3: 混合音频（旁白 + BGM）")
    print("=" * 60)

    audio_final = project / "audio_final.m4a"
    mix_audio(
        narration_concat, bg_music, audio_final,
        total_duration=video_dur,
        narration_vol=1.0, bg_vol=bg_vol, fade_out=2.0
    )
    print(f"  ✅ 音频混合完成")

    # ====== Step 4: 合并视频 + 音频 ======
    print("\n" + "=" * 60)
    print("🎞️ Step 4: 最终合成")
    print("=" * 60)

    final_path = project / "videos" / f"{project.name}_full.mp4"
    combine_video_audio(merged_silent, audio_final, final_path)

    final_size = os.path.getsize(final_path) / (1024 * 1024)
    final_dur = get_duration(final_path)
    print(f"\n🎉 最终视频完成!")
    print(f"  📁 {final_path}")
    print(f"  📏 {final_size:.1f}MB, {final_dur:.2f}s")
    print(f"  🎬 转场: {transition} ({transition_dur}s)")
    print(f"  🎙️ 旁白: {voice}")
    print(f"  🎵 BGM: {'有' if bg_music else '无'} (音量 {bg_vol*100:.0f}%)")

    # 清理临时文件
    for f in [merged_silent, narration_concat, concat_list, audio_final]:
        if f.exists():
            f.unlink()

    return str(final_path)


def main():
    parser = argparse.ArgumentParser(
        description="Post-Production Pipeline for AI Video (工业级后期制作)"
    )
    parser.add_argument("--project-dir", required=True,
                        help="项目目录路径")
    parser.add_argument("--narrations",
                        help='旁白文案 JSON: \'{"1": "文案1", "2": "文案2"}\'')
    parser.add_argument("--narration-dir",
                        help="已有旁白音频目录（优先于 --narrations）")
    parser.add_argument("--bg-music",
                        help="背景音乐文件路径")
    parser.add_argument("--voice", default="zh-CN-YunxiNeural",
                        help="Edge TTS 语音名称 (默认: zh-CN-YunxiNeural)")
    parser.add_argument("--transition", default="fade",
                        choices=["fade", "slideleft", "slideright",
                                 "wipeleft", "wiperight", "dissolve",
                                 "radial", "zoom"],
                        help="转场效果 (默认: fade)")
    parser.add_argument("--transition-dur", type=float, default=0.5,
                        help="转场时长/秒 (默认: 0.5)")
    parser.add_argument("--bg-vol", type=float, default=0.15,
                        help="背景音乐音量 0.0~1.0 (默认: 0.15)")

    args = parser.parse_args()

    narrations = None
    if args.narrations:
        narrations = json.loads(args.narrations)

    result = run_post_production(
        project_dir=args.project_dir,
        narrations=narrations,
        narration_dir=args.narration_dir,
        bg_music=args.bg_music,
        voice=args.voice,
        transition=args.transition,
        transition_dur=args.transition_dur,
        bg_vol=args.bg_vol,
    )

    if result:
        print(f"\n✅ 输出: {result}")


if __name__ == "__main__":
    main()
