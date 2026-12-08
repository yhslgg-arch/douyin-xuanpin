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
| 使用说明 | 怎么拉新数据、怎么加类目、怎么比价、怎么用 Claude Code |

顶部切类目，表头点一下排序，右上角能搜。

![带货商品](docs/img/02-带货商品.png)

![热门视频](docs/img/03-热门视频.png)

网页里「使用说明」那一页，把下面这些步骤也写了一遍。

![使用说明](docs/img/06-使用说明.png)

## 拉这周的新数据

网页里的是示例数据。想看最新一周，在自己电脑上跑脚本：只用 Python 3 自带的库（Mac 自带），不用装别的。浏览器不能直接调 Glasser 的接口，所以这一步要在终端里做。

1. **下载仓库**：右上角 **Code → Download ZIP**，解压。或者 `git clone https://github.com/yhslgg-arch/douyin-xuanpin.git`
2. **拿 Key**：去 [Glasser](https://app.glasser.ai/r/QY5TXUJQ) 注册（送 $1，够刷一遍 5 个类目），后台 Keys 页面新建一个。
3. **写进 .env**（只需第一次）：在解压出来的文件夹里

   ```bash
   cd douyin-xuanpin
   echo 'GLASSER_API_KEY=你的Key' > .env
   ```

4. **先算钱，再拉数据**：

   ```bash
   python3 scripts/pull.py --estimate      # 只算钱不花钱
   python3 scripts/pull.py                 # 拉全部类目；只拉某几个：python3 scripts/pull.py 美妆 日化
   python3 scripts/build.py                # 生成网页
   ```

5. **看结果**：双击 `index.html`。也可以在任何一个网页版里点「导入数据」，选 `data/workbench.json`。

不想敲命令：打开网页右上角「设置」，填 Key、勾类目，页面会算好费用、生成上面这几行，点「复制命令」粘贴到终端就行。

![设置](docs/img/05-设置Key.png)

每周想看新的，重复第 4、5 步。脚本会自动用星图最新一周、往前共 4 周的榜单。

几个开关：

- `TOP=20 python3 scripts/pull.py`：每个类目只查前 20 名达人，更便宜
- `FRESH=1 python3 scripts/pull.py`：忽略缓存全部重拉（默认拉过的文件不重复花钱）
- 中途断网直接重跑：同一天的同一个请求，Glasser 会把原来那次的结果还给你，不重复扣费

## 加一个新类目

默认 5 个类目：美妆、日化、3C 电器、食品饮料、服装配饰。星图里还有 40 多个类目能加。

1. **看有哪些能加**：

   ```bash
   python3 scripts/cats.py
   ```

   会列出两组：

   - **电商类目**（星图「品牌种草」榜）：美妆、日化、3C 电器、食品饮料、服装配饰、母婴宠物。只有前四个有带货榜，其他的用高潜榜。
   - **内容类目**（按达人内容分）：美食、母婴、生活家居、时尚、科技、汽车、旅行…共 35 个。用头部必选榜或涨粉黑马榜的达人，反查他们近 7 天的带货视频。头部达人不一定带货，挂车可能很少。

2. **加进来**：

   ```bash
   python3 scripts/cats.py add 母婴宠物                  # 自动挑榜：有带货榜用带货榜
   python3 scripts/cats.py add 美食 --board 涨粉黑马榜    # 指定用哪个榜
   ```

3. **拉数据**：

   ```bash
   python3 scripts/pull.py 母婴宠物 && python3 scripts/build.py
   ```

   网页顶部就多一个类目。一个类目约 $0.15–0.2。

4. **不要了**：`python3 scripts/cats.py remove 服装配饰`，再跑一次 `python3 scripts/build.py`。

加了哪些类目记在 `data/cats.json`。网页「设置」里的“再加一个类目”下拉框也能选，命令会自动带上加类目那一步。

## 比价

1. 在 `data/picks.json` 写要比的商品：

   ```json
   {"【北大博士团队研发】BOP修护牙膏": ["hap", "羟基磷灰石牙膏", "hydroxyapatite toothpaste"]}
   ```

   键是商品名开头几个字（要能对上网页里的商品名），值是：英文短名、1688 搜索词、英文搜索词。搜索词去掉品牌和营销词，只留品类和规格。

2. 跑：

   ```bash
   python3 scripts/compare.py              # 全部；只比某几个：python3 scripts/compare.py hap whiten
   python3 scripts/build.py
   ```

   每个商品约 $0.057（1688 一次，Amazon、TikTok Shop 各一次）。

## 用 Claude Code 跑

仓库里的 `skill/douyin-xuanpin` 是配套 Skill，复制到 `~/.claude/skills/` 下面就能用：

```bash
cp -r skill/douyin-xuanpin ~/.claude/skills/
```

然后直接说：

- 「刷新选品台，美妆和日化」：它先报价，你同意了才跑，跑完告诉你每个类目的看点
- 「把每个类目卖得最好的 3 个品比一下价」：它自己写 1688 和英文搜索词，报价后跑
- 「加一个母婴宠物类目」：它用 `cats.py` 查星图榜单目录、加进来，报价后拉数据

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
scripts/cats.py            看 / 加 / 去掉类目
scripts/build.py           汇总成 data/workbench.json 和 index.html
scripts/template.html      网页模板
data/workbench.json        汇总数据
data/picks.json            比价商品清单
data/cats.json             自己加 / 去掉的类目（cats.py 写的）
data/catalog_options.json  星图能加的类目清单（网页「设置」下拉框用）
skill/douyin-xuanpin/      Claude Code 配套 Skill
```

## 协议

MIT。作者：老杨啊 [@yhslgg](https://x.com/yhslgg)
