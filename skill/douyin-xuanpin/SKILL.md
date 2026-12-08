---
name: 抖音选品台
description: 抖音选品台是一个单文件网页工作台，盯抖音星图带货周榜（美妆、日化、3C电器、食品饮料、服装配饰，可加类目）：上榜达人近 7 天的带货视频、视频挂的商品、1688 同类货源价、Amazon 和 TikTok Shop 美国站售价。数据全部经 Glasser 按次付费调用。用户说"选品台""抖音选品""打开选品台""刷新选品台""刷新某个类目""这周哪个品卖得好""这个品 1688 多少钱""海外卖多少""加一个类目""有哪些类目能加""比一下价"时使用。不用于发视频、操作用户的抖音账号或批量抓取评论。
---

# 抖音选品台

一个离线的单文件网页（`assets/抖音选品台.html`），自带一份 2026-12-07 实跑的示例数据。这个 Skill 负责三件事：打开网页、刷新数据、比价。

## 先搞清楚两件事

- **数据放哪**：环境变量 `XUANPIN_HOME` 指定的目录；没设就自动用 `~/抖音选品台`（脚本会自己建）。下面命令里的 `$XUANPIN_HOME` 都指这个目录。
- **Glasser Key**：脚本按顺序找 环境变量 `GLASSER_API_KEY` → `$XUANPIN_HOME/.env` 里的 `GLASSER_API_KEY=` → 本机 glasser CLI 登录存的 Key。都没有就请用户去 Glasser 后台建一个 Key，让用户自己写进 `$XUANPIN_HOME/.env`。**不要让用户把 Key 贴进对话。**

## 打开网页

```bash
open "$XUANPIN_HOME/index.html"    # 刷新过就有这个文件
open "<本技能目录>/assets/抖音选品台.html"   # 没刷新过，看示例数据
```

地址后缀直接到某一页：`#v=products`（带货商品）、`#v=videos`（热门视频）、`#v=authors`（达人榜）、`&c=日化`（类目）、`#set`（设置）。

## 刷新数据（会花钱，先报价）

1. 先估算，把金额告诉用户，等用户点头：

```bash
python3 -I <本技能目录>/scripts/pull.py --estimate 美妆 日化
```

大致价格：每个类目约 $0.15（4 周榜单 + 每个上榜达人一次视频查询，每次 $0.002）；5 个类目约 $0.7。已经拉过的文件不重复花钱，`FRESH=1` 才全部重拉。

2. 用户同意后运行（不写类目就是全部；`TOP=20` 只查前 20 名达人，更便宜）：

```bash
python3 -I <本技能目录>/scripts/pull.py 美妆 日化
python3 -I <本技能目录>/scripts/build.py
open "$XUANPIN_HOME/index.html"
```

3. 告诉用户结果，按这个顺序：
   - 每个类目：上榜达人数、前 20 新面孔几个、和上周重合几个、近 7 天带货视频 / 挂车 / 成交额（`build.py` 会打印）
   - 每个类目成交额最高的 1–2 个品：名字、售价、近 7 天成交
   - 实际花费（`pull.py` 最后一行）
   - 不要编数字，`data/workbench.json` 里没有的就说没有

## 比价

比价清单在 `$XUANPIN_HOME/data/picks.json`（没有就用本技能自带的 `data/picks.json`）。格式：

```json
{"商品名开头几个字": ["英文短名", "1688 搜索词", "英文搜索词"]}
```

1. 用户说"比一下 XX"或"每个类目卖得最好的比一下"：从 `$XUANPIN_HOME/data/workbench.json` 找到商品全名，你来写搜索词——去掉品牌、营销词，留品类和核心规格（例：「【北大博士团队研发】BOP修护牙膏羟基磷灰石…」→ `羟基磷灰石牙膏` / `hydroxyapatite toothpaste`）。写进 picks.json。
2. 报价：每个商品约 $0.057（1688、Amazon、TikTok Shop 各一次）。`python3 -I <本技能目录>/scripts/compare.py --estimate`
3. 用户同意后：

```bash
python3 -I <本技能目录>/scripts/compare.py            # 全部
python3 -I <本技能目录>/scripts/compare.py hap whiten # 只比这几个英文短名
python3 -I <本技能目录>/scripts/build.py
```

4. 说结果时讲清楚：1688 是**同类货源**中位价，不是同款；Amazon / TikTok Shop 是美国站同类商品中位价。品牌货、套装、规格对不上的，要提醒用户倍数没参考价值。

## 加类目

1. 列出星图能加的类目（第一次会拉榜单目录，$0.001）：

```bash
python3 -I <本技能目录>/scripts/cats.py
```

电商类目（美妆、日化、3C电器、食品饮料、服装配饰、母婴宠物）用「品牌种草」榜，只有前四个有带货榜；内容类目（美食、母婴、生活家居、时尚…35 个）用头部必选榜 / 涨粉黑马榜的达人反查带货视频。告诉用户：内容类目的头部达人不一定带货，挂车可能很少。

2. 加进来（自动挑榜；用户指定榜就加 `--board 高潜榜`）：

```bash
python3 -I <本技能目录>/scripts/cats.py add 母婴宠物
```

3. 报价（一个类目约 $0.15–0.2），用户同意后：`python3 -I <本技能目录>/scripts/pull.py 母婴宠物 && python3 -I <本技能目录>/scripts/build.py`

4. 去掉类目：`python3 -I <本技能目录>/scripts/cats.py remove 类目名`，再跑 build.py

## 各种情况怎么办

- **报"没找到 Glasser Key"**：让用户建 Key 并写进 `$XUANPIN_HOME/.env`，不要让他贴进对话
- **报 402 / 余额不足**：请用户去 Glasser 后台充值，不要替用户操作付款
- **网络连不上**：脚本自带重试；还不行就让用户检查代理
- **某个类目 0 个达人**：这个类目这周没有这个榜，换榜（见「加类目」）
- **服装配饰挂车很少**：正常，高潜榜达人不一定带货，照实说

## 使用边界

- 只读公开榜单和公开视频数据，不登录、不操作用户的抖音账号
- 每次花钱前报价，等用户确认；不循环、不批量重跑
- 结论只用 `workbench.json` 里的数字，比价结果说清楚"同类"不是"同款"
