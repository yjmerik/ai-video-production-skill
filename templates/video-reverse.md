# 玩法 4: 视频逆向复刻 🔄

## 适用场景

用户提供一个参考视频，用豆包视觉模型逐帧分析提取结构化提示词，
然后修改内容/风格，用 Seedance 2.0 生成新的视频。

## 工作流

```
用户上传参考视频
  → 豆包视觉模型逐帧分析（运镜+主体+风格+光影+音频）
  → 输出结构化提示词
  → 用户修改内容/风格
  → GPT-Image-2 生成新起始帧（基于分析结果）
  → Seedance 2.0 生成新视频
```

## 豆包视觉模型分析提示词

### 超精细视频分析（完整版）

```
你是一位专业的影视分析专家。请对这个视频进行逐帧超精细分析，输出结构化描述。

## 1. 运镜方式分析
对每个镜头分析：
- 镜头类型：固定/平移/推拉/环绕/跟随/升降/手持/航拍
- 运动轨迹：从哪个方向到哪个方向，速度如何变化
- 焦距变化：广角→长焦？焦点切换？
- 视角级别：鸟瞰/俯视/平视/仰视/虫视
- 是否有焦距呼吸（微小的焦点波动）

## 2. 主体运动分析
- 各主体在画面中的起始位置（左/中/右，前景/中景/背景）
- 运动路径（直线/弧线/随机）和速度（快/中/慢）
- 主体间的空间关系变化
- 关键动作节点和时序

## 3. 画面风格分析
- 光线类型：自然光/人造光/混合光
- 光线方向：顺光/侧光/逆光/顶光/底光
- 色调倾向：暖色/冷色/中性/对比强烈
- 色彩饱和度：高饱和/低饱和/去色
- 画面质感：胶片感/数码感/油画感/素描感
- 颗粒度：细腻/轻微颗粒/明显噪点
- 压缩感：无压缩/轻微压缩/明显压缩痕迹

## 4. 时间节奏分析
- 总时长
- 镜头切换节点（秒数）
- 每个镜头持续时长
- 是否有慢动作/快进/定格
- 节奏感觉：舒缓/紧凑/变速

## 5. 音频特征分析
- 是否有人声/解说
- 环境音类型
- 背景音乐风格和情绪
- 音画同步关系

## 输出格式
每个场景/镜头用以下格式：
```
### 镜头 N (XXs-XXs)
- 运镜: [具体描述]
- 主体: [具体描述]
- 风格: [具体描述]
- 光影: [具体描述]
- 音频: [具体描述]
- Seedance提示词建议: [可以直接复制到Seedance的描述，200字以内]
```

请确保描述足够精确，以便我可以直接用这些描述在 Seedance 2.0 中复刻或修改这个视频。
```

### 快速分析（简化版）

```
请分析这个视频，给出：
1. 每个镜头的运镜方式（一句话）
2. 主体在做什么（一句话）
3. 画面风格关键词（5-10个）
4. 整体节奏感受

最后给出一段可以直接用于 Seedance 2.0 的提示词（≤2000字）。
```

## 内容修改提示词

### 风格迁移

```
基于以下视频分析结果，生成一段新的视频：
保持相同的运镜方式和节奏，但将风格改为{target_style}。
原视频分析：
{analysis_result}

新视频要求：
- 运镜：与原视频完全相同
- 主体：{subject_modification}
- 风格：{target_style}（如：水墨画/赛博朋克/吉卜力/印象派）
- 光影：适配新风格的光线设置
- 色调：适配新风格的色彩方案
```

### 内容替换

```
基于以下视频分析结果，生成一段新的视频：
保持相同的运镜、节奏和风格，但替换主体内容。
原视频分析：
{analysis_result}

替换规则：
- 原主体: {original_subject} → 新主体: {new_subject}
- 保持运动路径和速度不变
- 保持运镜方式不变
- 保持画面风格不变
- 只替换画面中的主体对象
```

### 风格增强

```
基于以下视频分析结果，生成一段增强版视频：
在原风格基础上提升画面质量。
原视频分析：
{analysis_result}

增强方向：
- 提高分辨率感（更清晰的细节）
- 增加电影级色彩调色
- 添加浅景深效果
- 增强光影对比
- 添加胶片颗粒质感
```

## GPT-Image-2 新起始帧生成

根据分析结果生成新的起始帧：

```python
# 提取原视频第一帧的风格描述
prompt = f"""
Based on video analysis, recreate the opening frame with modifications:
Original style: {style_description}
Original composition: {composition_description}
Modified subject: {new_subject}
Keep the same camera angle, lighting direction, and color grading.
{quality_keywords}
"""

# ZenMux
response = client.models.generate_images(
    model="openai/gpt-image-2",
    prompt=prompt,
    config=types.GenerateImagesConfig(
        number_of_images=1,
        http_options=types.HttpOptions(extra_body={
            "imageSize": "1536x1024", "quality": "high"
        })
    )
)
```

## Seedance 2.0 新视频生成

```python
# 组合分析结果 + 修改要求
seedance_prompt = f"""
{modified_analysis_summary}

{style_modification}

{content_modification}

Duration: {duration}s. {audio_instruction}.
"""

operation = client.models.generate_videos(
    model="bytedance/doubao-seedance-2.0",
    image=types.Image(image_bytes=new_frame_bytes, mime_type="image/png"),
    prompt=seedance_prompt,
    config=types.GenerateVideosConfig(
        aspectRatio="16:9",
        resolution="720p",
        durationSeconds=duration,
        generateAudio=True,
    )
)
```

## 注意事项

1. **提示词字数限制**：Seedance ≤2000字，如果分析结果太长需要精简
2. **精简策略**：保留运镜+核心动作+风格关键词，删除细节描述
3. **视频文件大小**：上传视频需 <20MB，超过需要先压缩
4. **分析精度**：豆包视觉模型对快速切换的视频分析精度较低，建议慢节奏视频
5. **多段视频**：如果参考视频有多个镜头，分段分析再分别生成

## 参数推荐

| 参数 | 推荐值 |
|------|--------|
| 分析模型 | `bytedance/doubao-seed-2.0-pro` |
| 视频采样率 | 0.3fps（原始直连时配置） |
| 新起始帧尺寸 | 与原视频相同宽高比 |
| 视频 resolution | 原视频分辨率或 `720p` |
| 视频 duration | 与原视频相同时长 |
