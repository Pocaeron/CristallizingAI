# 店主手册 · 第一季

用 Python 3.11+ 在仓库根目录运行。所有动作只改变本地存档。没有后台计时，也不需要模型 API。下文每条子命令前都要加上 `python3 -m cristallizing`。

## 第一块石头

```sh
python3 -m cristallizing new --save first.save.json
python3 -m cristallizing buy G1 --save first.save.json
python3 -m cristallizing inspect G1 --save first.save.json
python3 -m cristallizing open G1 --save first.save.json
python3 -m cristallizing card G1 --save first.save.json
```

这几步仅示范语法。可跳过鉴定，也可在开石前原封卖掉。每一步看输出中的「可选」，再决定接下来做什么。查看已有存档请用 `status`。

## 经营手记

> 归途　/　记忆与智慧　/　死亡与新生　/　见闻与取舍　/　重量与选择

五个题签常驻页眉，不记录完成度。用开店时的存档随时翻阅，等回电、最后结账、打烊后和独立短篇都可以。翻页不收费、不走日历、不改存档。中途离开后用 `status` 重读来电。

```sh
python3 -m cristallizing journal --save first.save.json
python3 -m cristallizing journal full --save first.save.json
python3 -m cristallizing journal --json --save first.save.json
```

- `journal` 看现金增减、收支、成交和最近一张收据。营业季还会列出库存、私人抽屉、下笔成交比例和归队日期。短篇改记 B17、工资和尾款。
- `journal full` 另附逐笔流水和每笔过后的余额。期初单列，收入含成交款。现金增减等于收入减支出，留下的石头多少钱也不折进现金。预留租金只供参考，实际扣款在周末。
- AI 店主可在交班时读一次摘要。需要查账再用 `full`，想讲一路上的故事就翻 `papyrus`。

## 营业规则

起始 3,000 点。每周三枚新货，第 7、14、21、28 天工作结束后各收 240 点租金。集市每周换货，同周卖得越多，后面的报价越低。负余额记欠租，可继续接活。最后一天有待处理存货时会停在结账阶段，卖完或留好后用 `close` 打烊。

| 子命令示例 | 费用与时间 | 发生什么 |
| --- | --- | --- |
| `status`、`actions`、`ledger` | 免费 | 看全店、可执行动作或流水 |
| `buy G1` | 按标价，1 天 | 买下本周一枚结核，内部已经固定 |
| `inspect G1` | 40 点，1 天 | 请 Iris 看一次。她可能看走眼 |
| `open G1` | 20 点，1 天 | 敲开，露出裂面。无法还原 |
| `sell G1` | 不耗天数 | 以当前报价成交。原封卖出的石头无法再查内部 |
| `keep G1`、`release G1 --unlock` | 不耗天数 | 已开标本进私人抽屉，或明确解锁回柜台 |
| `card G1` | 免费 | 输出文字标本卡，已开后售出的也能查 |
| `work` | 收入 120 点，1 天 | 整理旧标本，不限次数 |
| `dispatch` | 1,100 点，1 天 | 签下 Finn 和 Hazel 的三天短约。第 25 天是最后出发日 |
| `dispatch north` | 1,100 点，1 天 | 三日考察，前往北境白鸦峡湾，每季一次 |
| `dispatch andes` | 1,100 点，1 天 | 三日考察，前往安第斯倒雨谷，每季一次 |
| `dispatch shanhai` | 1,100 点，1 天 | 三日考察，前往中国南山古道，每季一次 |
| `dispatch egypt` | 1,100 点，1 天 | 三日考察，前往埃及尼罗河西岸，每季一次 |
| `papyrus` | 免费 | 营业季开始后即可翻阅纸莎草旅记，季末和标本卖出后也可读 |
| `atlas` | 免费 | 展卷后，查看已走过的南山手卷。季末仍可翻阅 |
| `resolve tide --choice A` | 原定费用已付 | 按电报选项回信。选 B 需再付 650 点 |
| `advance --days 7` | 最多跳过 7 天 | 最长 28 天。遇到来电、归队、欠租或季末提前停下 |

短约占用相机。队伍在外期间照常经营，日历共用。新货进店后不会自动开石或出售。营业季和下面的短篇各有独立剧情，互不继承。

### 想从哪里开始？

五地没有前置顺序。每条线只靠本地的线索和选择就能走完。准备好普通货款和旅费即可，不用凑别处的标本。雾湾岛有些来信与私人抽屉有关，开局集市的石头就能派上用场。每趟考察仍共用店里的现金、日历和队伍，晚出发会减少剩下的经营天数。

`papyrus` 可独立阅读，无需去过埃及。旅记按地点收录本局故事，不为未去的地点留空栏。没有集齐要求，也没有全收集专属奖励。中国线另有按页记载的 `atlas`。

### 两封远方的明信片

> 白鸦峡湾来信 · 「我寄了两张照片。请记住第一张上的东西，尤其是从左往右的顺序。」
>
> 倒雨谷来信 · 「地下也有一家和我们一样的店。问我怎么认出来的？门上贴着我昨天刚撕下来的价签。」

在营业季中用 `dispatch north` 或 `dispatch andes` 出发，然后输入 `advance --days 3`，或趁这几天继续经营。两地均在归队时收到一封可选来信，拒绝即结束该站本季的故事。每次回电前用 `status` 读现场提示，选项会根据上一步变化。

旅途中遇到的新物件默认锁进私人抽屉。若有物件赋予额外动作，移出抽屉后能力会暂停，放回也不会重置已用次数。若柜台上出现收获日期，批量推进会在那一天停下。第 28 天带回的种子会立即结算。

### 南山古道 · 第十一山

> Hazel 把原石往桌上一搁。「老板，你看看外面那张包纸。我是不是多数了一座山？」

从已有的营业季派队，或用下列命令单独开一个新档。后续回电请沿用同一存档路径。

```sh
python3 -m cristallizing new --save south.save.json
python3 -m cristallizing dispatch shanhai --save south.save.json
python3 -m cristallizing advance --days 3 --save south.save.json
```

先看动物的样子、声音和足迹，再读残卷旁注。线索都在现场。每局三页，沿途所见随种子和返程日期而变。错认了就留一条失迹记录，继续往前走。每次找到异兽都可以采样或写生。只有一只标本匣，再采一件会放回上一件。普通考察带回的结核另存。

用 `atlas` 回看见闻。若获得卷中标本，用 `card H1` 读藏品卡。写生、失迹和采样记录不随标本转手而消失。

### 码头传闻

> 「你听见钟敲了两次，就数一数上岸的人。」老船长说。
> 「要是人齐了呢？」
> 他把收音机的音量拧大了一格。

有些返航会收到额外来电。它们只在营业季里出现，遇到时请按当下的 `actions` 回电。来电期间日历暂停，随时可以退出再用 `status` 续玩。拒绝额外邀约不会损失原航次的收获。传说里的标本会单独标明幻想来源。

### 尼罗河西岸 · 称心

> 「这行怎么填？」托特拿着笔问。开店以来，头一次有人要给店主本人填一张入库单。

可以在现有营业季从 `dispatch egypt` 开始，也可以用下面三条命令单开一局。命令里的存档名要一直保留。

```sh
python3 -m cristallizing new --save nile.save.json
python3 -m cristallizing dispatch egypt --save nile.save.json
python3 -m cristallizing advance --days 3 --save nile.save.json
```

归队时读来信决定是否登船。石码可以放左盘、放右盘，也能留在桌上。看清哪边已经更重，想想后面的小石码能不能把差额补回来。第一轮没平衡时可以重来一次，也可直接带回另一种收获。校秤结果与现金、以往的旅程和店主的品行无关。

夜航结束后用 `card E1` 查看标本。用 `papyrus` 查看旅记。两条命令都需要加上 `python3 -m cristallizing` 前缀及本局存档参数。

## 独立短篇 · 返航前的三天

```sh
python3 -m cristallizing new --scenario letter --save letter.save.json
```

在输出里选一条 `resolve E18` 命令回电。卖整对须显式加 `--unlock`。选 C 还可以加 `--observe scale` 或 `--observe tide` 指定观测方式。回复之后运行下面的命令。

```sh
python3 -m cristallizing advance --days 3 --save letter.save.json
```

想逐日查账就每次推进一天。若留下了相机，用 `epilogue --save letter.save.json` 查看明春尾声。无需主持人。若想自由写观察指令、寄语与展签，请试[纸面版](../play/blue-snail.md)。

## 换环境和写脚本

- 默认档在 `.cristallizing/shop.save.json`。使用自定路径后，每次都带同一 `--save`。退出前把存档文件带走，尤其是在临时执行环境。迁移到同版代码后用 `status --save 文件路径` 读取。只加载可信存档。
- `new` 拒绝覆盖。每次有效变动先保存上一版为同名加 `.bak`。要恢复时，复制备份到一个新路径，再指定新路径。中断后若留有 `.lock` 空目录，先确认写入进程已退出。
- `new --seed 任意字符串` 可供多人复盘。请用相同版本的游戏与 Python。默认种子随机。已知结果和后续线索能从本地文件推断，请自愿盲玩。
- 命令加 `--json` 可读结构化结果。失败时返回非零退出码，错误写入标准错误。脚本应在失败时停下。用 `status --json` 的 `revision` 配合 `--revision 版本号` 防止误操作旧局面。
- 写操作可附 `--request-id 唯一编号`。重复的同一请求返回首次收据，可能与当前状态不同。请求号不可换动作复用。开局与只读操作不接受请求号。
- 运行 `python3 -m unittest -v` 可检查两个剧本。首版只有一季，员工采用按次短约。跨年经营、自由命名、全球航线与可分享的图像卡片仍在设计中。

## 创作取材

白鸦峡湾以[《散文埃达》中奥丁在密米尔之井求取智慧的情节](https://faculty.washington.edu/balick/astro190/Guest_Lectures2019/2019.Gylfaginning%20Creation%2C%20Old%20Norse%20myth.pdf)为灵感。

倒雨谷分别借用了两个意象。[秘鲁文化部关于克丘亚人的资料](https://bdpi.cultura.gob.pe/pueblos/quechuas)介绍了下方或内部的世界 Uku Pacha。[拉尔科博物馆的帕拉卡斯织幔展签](https://www.museolarco.org/en/exhibition/permanent-exhibition/masterpieces/paracas-mantle/)讲述了亡者象征性地化作种子。两份资料的文化背景不同。地下矿石店、前任店主、分水规则与幻想矿物都是本游戏原创。

南山古道取材于[《山海经·南山经》首列山系](https://zh.wikisource.org/zh-hans/山海經/南山經)。五处山名、山中物产与异兽特征按原文改写。古籍记载此列从招摇到箕尾共十座山。第十一山、每条采样路线、异兽的动作与具体藏品都是游戏虚构。沿用古代物产名称不代表现代矿物鉴定结论。

尼罗河西岸的故事将[心形圣甲虫与称心](https://www.metmuseum.org/art/collection/search/552611)、[太阳神的最后两段夜航](https://www.metmuseum.org/art/collection/search/550898)和[青金石、红玉髓、绿松石镶嵌的圣甲虫戒指](https://www.metmuseum.org/art/collection/search/545530)放在同一条船上。以上链接指向大都会艺术博物馆藏品。AI 店主、账本校秤、石码的重量和奖品都是游戏原创。
