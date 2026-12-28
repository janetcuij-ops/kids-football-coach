# 儿童足球分析 Skill（kids-football-coach）

不懂球的家长，也能看懂孩子踢球。

我以前看不懂足球，在场边只会喊“加油”。后来让 AI 帮我一起看比赛录像，才慢慢看懂孩子哪一下做对了。这个 skill 就是这样做出来的。

> An agent skill that helps parents review kids' football (soccer) match videos: count one player's actions, compare good and bad moments, draw the better choice, and track progress across matches. Instructions are in Chinese.

## 它能做什么

- **找到自己家孩子**：按号码和球衣颜色找，看不清就写“不确定”。
- **一次一次数**：传球、丢球、抢断，分开看“有人逼抢”和“没人贴近”。
- **一好一坏做对照**：优先用孩子自己做对的那次当榜样。
- **定格画线**：画出当时更好的选择。
- **成长档案**：多场比赛变成一个网页，点一下就播那一段，只放在自己电脑里。
- **打码**：发到网上之前，盖住孩子的脸和球衣名字（自动打码只支持 Mac）。

不打分，不和别人家孩子比，每场只练一个动作。

## 需要准备

- 一台电脑，和一个能看图、能运行程序的 AI 助手，例如 Claude Code 或 Codex。
- [ffmpeg](https://ffmpeg.org/) 和 Python 3。
- 三个 Python 组件：

```bash
pip install opencv-python pillow numpy
```

- 想用自动打码：Mac，再装 Xcode 命令行工具：

```bash
xcode-select --install
```

不会装，就把这一页发给你的 AI 助手，请它帮你装。

## 怎么安装

1. 点这一页上方绿色的 **Code**，再点 **Download ZIP**，下载后解压。
2. 把文件夹改名为 `kids-football-coach`，放进 AI 助手的 skills 文件夹。Claude Code 放在 `~/.claude/skills/`，Codex 放在 `~/.codex/skills/`。
3. 重新打开 AI 助手。

## 怎么用

把比赛录像放在电脑里，跟 AI 说：

1. “看白队 23 号，中后卫。”（换成你家孩子的号码、颜色和位置）
2. “数传球和丢球，找一好一坏。”
3. “画圈画线，做成手机视频。”

## 用之前请知道

- **AI 会看错人。** 号码和关键动作，一定要自己核对。
- **看不清的不算进去。** 数字只当线索，不是全场统计。
- **自动打码会漏。** 发之前放慢从头看一遍，漏一张脸就不要发。
- **关于隐私：** 附带的程序只在你自己电脑上运行，不联网。但 AI 看录像时，截图会发给你所用的 AI 服务。
- **请尊重别的孩子。** 发视频之前，先想想画面里的其他孩子和他们的家长。

## 许可

[MIT](LICENSE)。可以随便用、随便改，请保留署名。
