# 玩法 3: 游戏实机录屏 🎮

## 适用场景

模拟游戏实机录屏画面，生成看起来像真实游戏玩法的视频。
支持 RPG、FPS、MOBA、开放世界等各类游戏风格。

## 工作流

```
用户描述游戏类型和场景
  → GPT-Image-2 生成多张一致性图片（角色/菜单/场景）
  → Seedance 2.0 提示词驱动交互动作
```

## GPT-Image-2 提示词模板

### 游戏画面基础模板

```
Actual gameplay screenshot from {game_genre} game.
{scene_description}. {character} is {action}.
Game UI visible: health bar at top-left, minimap at bottom-right,
skill cooldown icons at bottom center, item quick-bar above skills.
{game_engine} quality graphics, {art_style} art direction.
{resolution} resolution, 60fps screenshot, no motion blur.
{game_name} inspired aesthetic.
```

### FPS 射击游戏

```
First-person shooter gameplay screenshot.
Player holds a {weapon} in the lower right of frame (FPS view).
Crosshair centered on screen. Enemy {enemy_description} visible through
{environment} environment. HUD shows: ammo count (30/90), health (85HP),
minimap in corner showing ally/enemy positions.
Unreal Engine 5 quality, ray-traced lighting, photorealistic textures.
No motion blur, crisp 4K screenshot. Call of Duty style HUD design.
```

### RPG 角色扮演

```
Third-person RPG gameplay screenshot. {character_name} ({race} {class})
stands in {environment}. Character wears {armor_set} with {weapon_equipped}.
Game UI: character portrait top-left with HP/MP bars, quest tracker on right,
ability bar at bottom with 8 skill icons, chat window bottom-left.
Dialogue box appears: "{dialogue_text}"
{art_style} graphics, beautiful environment with volumetric lighting.
{game_inspiration} inspired aesthetic.
```

### MOBA (Dota/LoL风格)

```
MOBA gameplay screenshot (top-down isometric view).
{character_name} uses {ability} in the middle of a teamfight.
Ability particles and effects visible: {effect_description}.
Minimap in bottom-right corner showing lane positions.
Kill feed in top-right: "{kill_feed_text}".
Character stats bar at bottom with level, HP, MP, items.
{art_style} art direction, colorful ability effects.
{game_reference} style UI layout.
```

### 开放世界

```
Open world exploration gameplay screenshot. Player character {description}
stands on a {location} overlooking {vista}. Beautiful {time_of_day} lighting
with {weather} weather effects.
Game UI minimal: compass bar at top center, health/stamina bars top-left,
interact prompt "{button} - {action}" near interactive object.
{engine} quality rendering, volumetric fog, dynamic shadows.
{game_inspiration} inspired vast landscape. 4K screenshot quality.
```

### 游戏菜单界面

```
Video game main menu screen. Game title "{game_name}" in {font_style} font
centered at top. Menu options listed vertically: Continue, New Game, Load,
Settings, Credits. Background shows {background_scene} with slow camera pan.
{art_style} aesthetic. UI elements in {ui_color} color scheme.
Platform: {platform}. Save slot indicator showing {save_info}.
```

## Seedance 2.0 视频提示词模板

### FPS 战斗场景

```
First-person gameplay footage. The player's weapon {weapon} is visible
at the bottom-right of screen. The camera moves with mouse-look precision,
tracking targets through the {environment}. Enemy appears and the player
fires, muzzle flash illuminating the scene. The crosshair follows smoothly.
Camera has slight weapon sway while moving. 60fps smooth gameplay feel.
No cinematic effects - pure raw gameplay footage quality.
```

### RPG 战斗/技能释放

```
Third-person RPG gameplay footage. {character} performs {ability} animation.
The ability creates {particle_effect} that spreads across the battlefield.
Enemy reacts with hit-stun animation. Camera orbits slightly to follow the action.
UI remains static at screen edges. The character's movement is responsive
and game-like, not cinematic. Smooth 60fps game engine quality.
Ability cooldown indicators flash on the bottom HUD bar.
```

### 游戏菜单操作

```
Video game menu navigation. The cursor moves down through menu options
with highlight animation: Continue → New Game → Settings.
Each option lights up as the cursor passes over it.
Background scene slowly pans with parallax effect.
Selection confirmed with a subtle flash animation.
Smooth 60fps UI animation, responsive controller-style navigation.
```

### 开放世界探索

```
Open world gameplay footage. Player character runs across {terrain}
toward {landmark}. Camera follows in third-person with smooth tracking.
Character animation includes running cycle, jumping over obstacles,
and glancing at points of interest. Day-night cycle visible in sky.
UI compass at top rotates as player changes direction.
Minimal HUD, immersive exploration feel. 60fps smooth gameplay.
```

## 一致性技巧

### 保持 UI 一致性

1. 首次生成时详细描述所有 UI 元素位置
2. 后续帧用 `edit_image` 保持 UI 布局不变
3. 或者：先生成无 UI 的纯净画面，后期叠加 UI

### 角色一致性

```python
# ZenMux: 用 edit_image 保持角色不变，只改场景
edit_response = client.models.edit_image(
    model="openai/gpt-image-2",
    prompt="Same character, now in a forest dungeon. Keep identical UI layout and character design.",
    reference_images=[
        types.RawReferenceImage(reference_id=1, reference_image=previous_game_frame)
    ]
)
```

### 多视角生成

```
同一角色/场景，分别生成：
1. 第一人称视角（FPS）
2. 第三人称视角（RPG）
3. 俯视/等距视角（MOBA/策略）
4. 过场动画视角（电影式）
```

## 参数推荐

| 参数 | 推荐值 |
|------|--------|
| 游戏画面尺寸 | `1536x1024` (横屏) 或 `1024x1536` (竖屏/手游) |
| 视频 aspectRatio | `16:9`（PC/主机）/ `9:16`（手游） |
| 视频 resolution | `720p`（快速）/ `1080p`（出片） |
| 视频 duration | 5s（单技能）/ 10s（连续动作） |
| generateAudio | `true`（游戏音效自动生成） |
