# 抖音选品台

5 个类目的抖音带货榜，一个页面盯住。

抖音选品台是一个单文件网页工作台：拉抖音星图带货周榜，看上榜达人近 7 天发的带货视频、视频挂的商品，再去 1688 搜同类货源价、查 Amazon 和 TikTok Shop 美国站卖多少。

**在线看示例：<https://yhslgg-arch.github.io/douyin-xuanpin/>**

也可以下载到本地：点右上角 **Code → Download ZIP**，解压后双击 `index.html`。

![总览](docs/img/01-总览.png)

## 先知道三件事

- 打开就能看：网页里带着一份 2026-12-07 实跑的数据（美妆、日化、3C 电器、食品饮料、服装配饰），不用填任何东西。
- 想看这周的、看你自己的类目，要填 [Glasser](https://app.glasser.ai/r/QY5TXUJQ) 的 Key。数据全部经 Glasser 调用，按次付费，5 个类目刷一遍约 $0.7，比价每个商品约 $0.057。
- Key 只存在你自己电脑上（浏览器本地存储或项目里的 `.env`），网页和脚本只把它发给 Glasser。

## 网页里有什么

| 页面 | 看什么 |
|---|---|
| 总览 | 每个类目本周的看点：前 20 新面孔几个、和上周重合几个、近 7 天带货视频和成交额、卖得最好的品 |
| 带货商品 | 上榜达人视频里挂的所有商品：抖音售价、近 7 天成交额、带货视频数、播放量、1688 同类价、Amazon、TikTok Shop、Amazon ÷ 1688 倍数 |
| 热门视频 | 近 7 天的带货视频：播放、点赞、评论、完播率、成交额、挂的商品，点标题直接打开抖音 |
| 达人榜 | 本周星图带货榜：名次、粉丝、成交额区间、下单率、近 4 周在榜几次，新上榜的标红 |

顶部切类目，表头点一下排序，右上角能搜。

![带货商品](docs/img/02-带货商品.png)

![热门视频](docs/img/03-热门视频.png)

## 刷新成你自己的数据

浏览器不能直接调 Glasser 的接口，所以刷新在本机跑三个脚本。只用 Python 3 自带的库，不用装任何东西。

1. 去 [Glasser](https://app.glasser.ai/r/QY5TXUJQ) 注册，在后台建一个 Key。
2. 打开网页右上角「设置」，填 Key、勾类目，页面会算好费用、生成命令，点「复制命令」。

   ![设置](docs/img/05-设置Key.png)

3. 在项目目录的终端里粘贴运行。命令大概是这样：

   ```bash
   echo 'GLASSER_API_KEY=你的Key' > .env      # 只需第一次
   python3 scripts/pull.py                     # 拉榜单和达人视频，可以只写某几个类目：python3 scripts/pull.py 美妆 日化
   python3 scripts/compare.py                  # 可选：比价，商品清单在 data/picks.json
   python3 scripts/build.py                    # 生成 index.html
   ```

4. 跑完 `index.html` 就是最新的。也可以在任何一个网页版里点「导入数据」，选 `data/workbench.json`。

几个开关：

- `python3 scripts/pull.py --estimate` 只算钱不花钱
- `TOP=20` 每个类目只查前 20 名达人，更便宜
- `FRESH=1` 忽略缓存全部重拉（默认拉过的不重复花钱）
- 中途断网直接重跑：同一天的同一个请求，Glasser 会把原来那次结果还给你，不重复扣费

## 用 Claude Code 跑

仓库里的 `skill/douyin-xuanpin` 是配套 Skill，复制到 `~/.claude/skills/` 下面就能用：

```bash
cp -r skill/douyin-xuanpin ~/.claude/skills/
```

然后直接说：

- 「刷新选品台，美妆和日化」：它先报价，你同意了才跑，跑完告诉你每个类目的看点
- 「把每个类目卖得最好的 3 个品比一下价」：它自己写 1688 和英文搜索词，报价后跑
- 「加一个母婴类目」：它去查星图榜单目录，写好配置再刷新

## 比价怎么算的

- 1688：用关键词搜，去掉广告位，取 10 条结果的中位价。**是同类货源，不是同款。**
- Amazon / TikTok Shop：美国站同样取中位价，Amazon 去掉广告位。
- 倍数按 1 美元 = 7.2 元估算。品牌货、套装、规格对不上的，倍数没有参考价值。

## 数据来源

| 数据 | 来源 | 经 Glasser 调用的接口 | 单价 |
|---|---|---|---|
| 星图带货周榜、高潜榜 | TikHub 抖音星图接口 | `xingtu_v2/get_ranking_list_data` | $0.002 / 次 |
| 达人近 7 天带货视频和商品 | TikHub 抖音星图接口 | `xingtu_v2/get_author_convert_videos_or_products` | $0.002 / 次 |
| 1688 同类货源 | Apify 1688 Scraper | `sourabhbgp/1688-scraper` | 约 $0.055 / 次 |
| Amazon 美国站 | AnyAPI | `amazon.search` | 约 $0.00075 / 次 |
| TikTok Shop 美国站 | AnyAPI | `tiktok_shop.search` | 约 $0.00095 / 次 |

星图带货榜目前只有美妆、日化、3C 及电器、食品饮料四个类目。服装配饰没有带货榜，用的是同周高潜榜的达人反查，挂车的很少。

## 目录

```
index.html                 网页（数据内嵌，双击就能开）
scripts/glasser_api.py     Glasser HTTP 接口，Python 标准库
scripts/pull.py            拉榜单和达人视频
scripts/compare.py         比价
scripts/build.py           汇总成 data/workbench.json 和 index.html
scripts/template.html      网页模板
data/workbench.json        汇总数据
data/picks.json            比价商品清单
data/cats.json             （可选）自己加的类目
skill/douyin-xuanpin/      Claude Code 配套 Skill
```

## 协议

MIT。作者：老杨啊 [@yhslgg](https://x.com/yhslgg)
