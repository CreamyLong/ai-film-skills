# 全片色彩脚本（Color Script）导演工艺

Pixar、高完成度电影和精品剧集在进入逐场资产与分镜前，都会先拉出一张把全片所有场次排成一行的 **Color Script（色彩脚本）**。缩到很远眯起眼睛看，它就像一张视觉心电图：你一眼就能看出高潮在哪里爆发、压抑在哪里收紧、结局有没有回到新的平衡。

## 1. 色彩脚本管哪五个宏观变量

| 变量 | 可选取值与含义 | 叙事作用 |
|---|---|---|
| **主色域（`dominant_palette`）** | 例如“冷灰混凝土 + 暗钠灯黄”或“米白日照 + 暖木” | 决定本场占画面 60%–70% 的基底情绪 |
| **强调色（`accent_color`）** | 仅留 1 个高辨识度点缀（如红围巾、警戒灯、烫金信封） | 引导观众第一时间锁定核心人物或关键物证；全片不乱用 |
| **明度档（`key_luminance`）** | `high`（高调明亮）、`mid`（中调自然）、`low`（低调暗场） | 控制视觉重量与呼吸空间；连续三场以上全 `low` 极易产生视觉疲劳 |
| **反差度（`contrast`）** | `low`（柔和阴天/回忆）、`medium`（常规叙事）、`high`（尖锐对峙/危局） | 用光比松紧表现戏剧压力，而不是单靠大声台词 |
| **色温带（`temp_kelvin_band`）** | `cool`（冷调 5600K–8000K）、`neutral`（中性 4500K–5600K）、`warm`（暖调 2700K–4200K）、`mixed_contrast`（冷暖对冲） | 区分安全区与危险区、回忆与当下、室内庇护与室外威胁 |

## 2. 常见宏观视觉弧线模式

- **温差剥离弧（由暖入冷再回微暖）**：适用于悬疑/家庭裂变/背叛题材。开篇建立生活暖意，真相逼近时色温逐步冷却、明度压低、反差拉尖，真相落地后给极克制的晨光或中性白建立余韵。
- **压抑破局弧（低明度低饱和 → 高潮单一强强调色刺破 → 开阔高调）**：适用于逆袭、越狱、反杀或突破困境。前面主动压住饱和度与空间开度，把最强烈的色彩和高光留给全片唯一的翻转高潮。
- **双世界对冲弧**：两个对立阵营或双时空各锁一套互补的材质与色温语言，交叉剪辑时观众无需字幕就能 0.3 秒认出切到了哪条线。

## 3. 连续时空纪律

只要相邻两场标了 `continuous_with_prev: true`（例如同一晚同一屋檐下紧接发生），主光方向、色温带和明度档不得无故大跨度跳变；除非剧本里存在明确的光源改变事件（例如“拉断电闸”“拉开窗帘”“警车红蓝灯扫进窗口”），且该事件必须写入 `light_motivation`。

## 4. `color_script.json` 最小合同

```json
{
  "project_id": "ep001_lookdev_v1",
  "overall_visual_thesis": "从阴郁荧光办公室逐步收缩至高反差暖冷对冲审讯室，结局落入克制冷晨光",
  "scenes": [
    {
      "scene_id": "SC01",
      "act": "opening",
      "dramatic_beat": "日常潜伏与异常发现",
      "dominant_palette": ["desaturated_slate", "pale_fluorescent_green"],
      "accent_color": "red_seal_folder",
      "temp_kelvin_band": "cool",
      "key_luminance": "mid",
      "contrast": "low",
      "light_motivation": "阴天窗光配合顶置冷白日光灯",
      "continuous_with_prev": false,
      "risk_tier": "low",
      "asset_group": ["C01", "S01", "P01"]
    },
    {
      "scene_id": "SC02",
      "act": "climax",
      "dramatic_beat": "父子摊牌与证据反转",
      "dominant_palette": ["deep_charcoal", "amber_desk_lamp"],
      "accent_color": "cold_window_rim",
      "temp_kelvin_band": "mixed_contrast",
      "key_luminance": "low",
      "contrast": "high",
      "light_motivation": "桌面唯一暖钨丝台灯对冲窗外冷蓝路灯",
      "continuous_with_prev": false,
      "risk_tier": "poc_gate",
      "poc_hypothesis": "验证低照度冷暖双光源下双人同框身份与暗部噪点是否稳定",
      "asset_group": ["C01", "C02", "S02", "P01"]
    }
  ]
}
```
