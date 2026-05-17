# 玩法 1: 体育赛事直播镜头 🏀

## 适用场景

模拟体育赛事（NBA/FIFA/世界杯/奥运等）的电视直播画面，生成超写实视频片段。

## 工作流

```
用户描述比赛场景
  → GPT-Image-2 生成"直播截图"风格的起始帧
  → Seedance 2.0 生成 5-10 秒运动视频
```

## GPT-Image-2 起始帧提示词模板

### 基础模板

```
Live sports broadcast screenshot of {sport} match.
{scene_description}.
Filmed with a professional broadcast camera at {venue}.
Shallow depth of field, compressed broadcast quality, slight motion blur.
Visible broadcast overlay with score ticker, team logos, and game clock.
The shot captures {subject} in mid-action.
Arena lighting with bright floodlights, {crowd_description}.
4K broadcast quality, ESPN/sky sports style framing.
```

### NBA 篮球模板

```
Live NBA broadcast screenshot. A basketball player wearing {team_jersey}
performs a slam dunk over a defender. Shot from baseline camera angle,
shallow depth of field with crowd blur in background.
Visible ESPN-style scoreboard overlay at top, showing {score} with {time_remaining}.
Compressed broadcast quality, slight autofocus breathing, handheld camera micro-shake.
Bright arena floodlights creating lens flare. 4K broadcast quality.
```

### 足球模板

```
Live Premier League broadcast screenshot. A footballer in {kit_color} kit
dribbles past two defenders at high speed. Camera tracks from sideline,
shallow depth of field with stadium background blur.
Sky Sports-style overlay with score {score}, match time {time}.
Compressed transmission quality, motion blur on ball and feet.
Evening stadium floodlights, partially clouded sky. Broadcast quality 1080p.
```

### 网球模板

```
Live Wimbledon broadcast screenshot. Tennis player performing a powerful serve
at center court. Camera positioned at low angle behind the baseline.
Ultra-shallow depth of field, only player in focus, crowd and linesperson blurred.
BBC-style minimal overlay with player name and score.
Grass court surface visible, afternoon light with slight cloud cover.
Broadcast quality, slight handheld shake.
```

## Seedance 2.0 视频提示词模板

### 运动镜头（通用）

```
Camera slowly pushes forward tracking {athlete} as they {action}.
The lens follows the ball/player with professional broadcast fluidity.
Shallow depth of field keeps the subject sharp while background crowd blurs.
Subtle handheld shake and autofocus micro-adjustments add broadcast authenticity.
The scene captures the intensity and speed of professional sports.
Duration: {duration}s, broadcast quality footage.
```

### 慢动作回放

```
Ultra slow-motion replay of {sport} moment. {athlete} performs {action}
at 1/10th speed. Every muscle movement and sweat droplet visible.
Camera orbits slightly around the subject, capturing the motion from multiple angles.
Dramatic lighting emphasizes the athlete's form. Broadcast replay graphics overlay.
Cinematic shallow depth of field, lens flare from stadium lights.
```

### 观众反应镜头

```
Camera pans across the stadium crowd as they react to the {event}.
Fans jumping, cheering, waving flags. Shallow depth of field with
foreground fans in focus, background crowd slightly blurred.
Handheld camera follows the wave of excitement through the stands.
Broadcast quality, natural stadium lighting.
```

## 关键技巧

1. **提示词必须包含的关键词**：`shallow depth of field`、`broadcast quality`、`compressed`、`motion blur`
2. **避免过于复杂的动作**：Seedance 对复杂运动（多人同时不同方向）处理不佳
3. **起始帧质量决定视频质量**：花时间调整 GPT-Image-2 提示词直到起始帧完美
4. **音频**：设置 `generateAudio=True`，Seedance 会自动生成解说/欢呼声
5. **时长**：5秒适合单动作（扣篮/射门），10秒适合连续动作（运球过人）

## 参数推荐

| 参数 | 推荐值 |
|------|--------|
| 起始帧尺寸 | `1536x1024` (16:9) |
| 视频 aspectRatio | `16:9` |
| 视频 resolution | `720p`（快速迭代）/ `1080p`（出片） |
| 视频 duration | 5s（单动作）/ 10s（连续） |
| generateAudio | `true` |
