# 玩法 2: 故事板→视频 📖

## 适用场景

用 GPT-Image-2 生成多格分镜故事板，再用 Seedance 2.0 根据故事板生成连贯视频。
适合动画片段、短片、叙事性视频。

## 工作流

```
用户描述故事情节
  → GPT-Image-2 生成一张多格故事板图（包含多个场景格子）
  → 可选：在故事板旁边放置角色设定图保持一致性
  → Seedance 2.0 "根据故事板生成视频"
```

## GPT-Image-2 故事板提示词模板

### 基础故事板模板

```
A detailed storyboard layout with {N} panels arranged in a grid.
Panel 1: {scene_1_description}
Panel 2: {scene_2_description}
Panel 3: {scene_3_description}
...
Consistent character design across all panels. Clean line art style
with light coloring. Each panel shows a different moment in the story.
On the right side, a character reference sheet showing the main character
from front, side, and 3/4 view for consistency.
White background, professional storyboard artist quality.
```

### 动画风格模板

```
Anime-style storyboard layout with {N} panels in a 2-row grid.
Story: {story_summary}

Panel 1: {scene_1}
Panel 2: {scene_2}
Panel 3: {scene_3}
Panel 4: {scene_4}

Each panel features the same {character_name} with consistent design:
{character_description}. The character appears in the same art style
(cel-shaded anime, big expressive eyes, {color_palette}).
On the right margin, a character turnaround sheet showing {character_name}
in multiple angles. Studio Ghibli inspired color palette.
```

### 电影分镜模板

```
Cinematic storyboard for a {genre} short film. {N} panels in grid layout.

Panel 1 (Wide shot): {opening_scene}
Panel 2 (Medium shot): {scene_2}
Panel 3 (Close-up): {scene_3}
Panel 4 (Over-the-shoulder): {scene_4}
Panel 5 (Dutch angle): {scene_5}
Panel 6 (Wide shot): {closing_scene}

Camera angles and movement notes written below each panel.
Mood: {mood}. Lighting: {lighting_style}.
Professional storyboard artist quality, pencil sketch with color wash.
Character consistency maintained across all panels.
```

## Seedance 2.0 视频提示词模板

### 故事板驱动视频生成

```
An animated sequence following a storyboard. 

Scene 1: {scene_1_action}. The camera {camera_1_movement}.
Scene 2: {scene_2_action}. {camera_2_movement}.
Scene 3: {scene_3_action}. {camera_3_movement}.

The animation flows naturally between scenes with smooth transitions.
Character design stays consistent throughout. {style_description}.
{mood} atmosphere. {duration} seconds total.
```

### 单场景细化（如果分别生成）

```
{style} animation. {character_name} {action_description}.
The camera {camera_movement}. {lighting} lighting creates {mood} atmosphere.
Background elements: {background_details}.
Character expression changes from {expression_start} to {expression_end}.
{color_palette} color scheme. Smooth animation at 24fps feel.
```

## 一致性技巧

### 方法 1: 角色设定图放旁边

```
A storyboard layout with 4 panels on the left side.
On the right side, a character reference sheet showing the protagonist:
a {age}-year-old {gender} with {hair}, {eyes}, wearing {outfit}.
Front view, side view, and back view for consistency.

Panel 1: {scene_1}
Panel 2: {scene_2}
Panel 3: {scene_3}
Panel 4: {scene_4}

The character in all panels matches the reference sheet exactly.
```

### 方法 2: 使用 edit_image 保持一致性

```python
# ZenMux 方式
edit_response = client.models.edit_image(
    model="openai/gpt-image-2",
    prompt="Change to next scene: {next_scene}. Keep the exact same character design.",
    reference_images=[
        types.RawReferenceImage(reference_id=1, reference_image=previous_frame)
    ]
)
```

### 方法 3: 生成角色图 → 逐帧编辑

1. 先生成角色设定图
2. 用 `edit_image` 逐帧修改场景，保持角色不变
3. 每帧作为 Seedance 的起始帧

## 节奏控制

| 场景类型 | 推荐时长 | 运镜 |
|---------|---------|------|
| 开场/建立镜头 | 5-8秒 | 缓慢前推或横移 |
| 角色出场 | 3-5秒 | 中景到特写 |
| 对话场景 | 5-10秒 | 正反打 |
| 动作场景 | 5秒 | 快速切换 |
| 结尾/收束 | 5-8秒 | 缓慢后拉 |

## 参数推荐

| 参数 | 推荐值 |
|------|--------|
| 故事板尺寸 | `1536x1024` 或 `1024x1536` |
| 单帧尺寸 | `1536x1024` |
| 视频 aspectRatio | `16:9` |
| 视频 resolution | `720p`（预览）/ `1080p`（出片） |
| 视频 duration | 5s（单场景）/ 10s（多场景） |
