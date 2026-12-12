# InfoSeek — 基于 Lucene 的搜索引擎

信息检索课程 **实验二：基于 Lucene 的搜索引擎搭建** 的完整实现。

从零搭了一条真实可跑的检索链路：**网页搜集 → 网页预处理 → 建索引 → 查询 → 用户界面（含网页快照）**，
不是界面模拟，底层是真正的 Apache Lucene 9.11 + 中文分词 + BM25 排序。

```
爬虫(BFS/robots/去重)  →  原始网页(HTML)  →  去噪&正文抽取  →  Lucene 索引  →  5 种查询模式  →  Web 界面 + 快照
     Crawler                 data/pages        HtmlProcessor      IndexWriter     SearchService     WebServer
```

---

## 1. 环境要求

| 项目 | 版本 |
|---|---|
| JDK | 17+（本机验证 17.0.20） |
| Maven | 3.8+（仅打包用；已提供打包好的 `target/infoseek.jar`） |
| 浏览器 | Chrome / Edge 等现代浏览器 |

## 2. 快速开始（一键演示）

```bash
# Windows
run.bat                # 默认：日常内容 112 篇（新闻 + 生活科普），直接可搜
run.bat demo           # 内置示例站点 18 页，现场抓取 → 建索引 → 检索（离线可用）
run.bat real           # 技术博客 80 页（ruanyifeng.com）

# macOS / Linux / Git Bash
./run.sh
./run.sh demo
./run.sh real
```

不带参数时等价于：

```bash
java -Ddata.dir=data-life -jar target/infoseek.jar serve --port=8080
```

默认直接启动已建好的日常语料索引（`data-life/`，112 篇），打开就能搜新闻、科普这类内容；
索引缺失时会先抓取再建索引。`demo` 与 `real` 同理，都可用第二个参数指定端口，如 `run.bat demo 8081`。

其中 `demo` 走完整链路：发布示例站点（`data/seed`，18 个中文技术页面，带导航/侧栏/广告/评论等真实噪声）
→ 抓取 → 建索引 → 在 <http://127.0.0.1:8080> 启动搜索界面，适合演示"从零抓取"的过程。

三套语料的分工：`data-life/` 是默认语料（115 页新闻与生活科普，索引 112 篇），
`data/` 用于控制变量（18 页技术笔记），`data-real/` 用于真实网络验证（80 页技术博客）。
默认入口选日常内容，是因为"能不能搜自己想搜的东西"比"能不能搜实验术语"更能体现系统可用性；
跨主题的对照见实验报告 9.6 节。

首页「试试」里的示例词不是写死的，而是由 `/api/examples` 从当前索引取：
只保留出现 3 篇以上、文档频率不超过全库五分之一的词，并剔除站点名与新闻套话，
所以换语料后示例词会随之变化，不会出现"点进去全零命中"。

> 重新打包（修改源码后）：`mvn -q package -DskipTests`

## 3. 抓取真实站点

```bash
# 抓取一个真实中文站点，限制 100 页、深度 2、抓取间隔 300ms
java -jar target/infoseek.jar crawl --seeds=https://www.ruanyifeng.com/blog/ --max=100 --depth=2 --delay=300

# 再建索引并启动界面
java -jar target/infoseek.jar index --rebuild
java -jar target/infoseek.jar serve --port=8080
```

已实测：抓取 `ruanyifeng.com` 6 页 → 索引 6 篇（平均正文 5939 字，噪声 32%）→ 检索「本周」正确命中周刊正文。

## 4. 命令一览

| 命令 | 作用 |
|---|---|
| `demo` | 一键演示：示例站点 → 抓取 → 建索引 → 启动界面 |
| `crawl --seeds=... [--max] [--depth] [--delay] [--robots=false]` | 网页搜集 |
| `index [--rebuild]` | 建索引（默认增量更新，`--rebuild` 清空重建） |
| `serve [--port=8080] [--host=127.0.0.1]` | 只启动界面 |
| `search "查询词" [--mode=auto\|phrase\|boolean\|substring\|fuzzy] [--size=10] [--or]` | 命令行检索，便于人工评定 |
| `eval --queries="查询1\|查询2"` | 多查询 × 5 模式的对比实验 → `data/out/eval-*.csv` |
| `bench [--steps=10,20,40]` | 索引构建效率实验 → `data/out/bench-index.csv` |
| `stats` | 查看索引统计 |

## 5. 系统设计

### 5.1 网页搜集（`crawler/Crawler.java`）

- **BFS 广度优先**：种子 → 抽链 → 入队，同站点约束（只抓种子 host）
- **URL 规范化**：去片段、补根路径、统一大小写、保留必要查询串
- **内容级去重**：正文 SHA-1 相同即视为重复（解决 `/` 与 `/index.html` 重复抓取）
- **robots.txt**：简化解析 `User-agent` 分组 + `Allow/Disallow` 前缀，最长匹配优先
- **礼貌性**：可配置抓取间隔、超时、UA、单页 4MB 上限
- **字符集识别**：优先 HTTP 头，其次 `<meta charset>`（兼容 GBK 站点），兜底 UTF-8
- 原始 HTML 统一落盘为 UTF-8（`data/pages/<id>.html`），元数据追加到 `data/meta.jsonl`

> Heritrix 的原理与配置见 [`docs/heritrix.md`](docs/heritrix.md)，本项目内同时提供了遵循同样约束的轻量爬虫，便于单机复现。

### 5.2 网页预处理（`preprocess/HtmlProcessor.java`）

1. 移除 `script/style/noscript/iframe/form` 等非正文节点
2. 按语义移除 `nav/header/footer/aside`，再按类名黑名单清掉 `.sidebar/.ad/.comment/.breadcrumb` 等模板块
3. 在 `article/main/#content/.post` 等候选容器中选正文最长者作为正文区
4. 按块级元素抽段落、归一化空白，**统计噪声占比**（被丢弃文本 / 原始全文）

实测示例站点：**平均噪声占比 43.9%，平均正文 467 字** —— 说明模板噪声占近一半，去噪是必要的。

### 5.3 索引（`index/IndexBuilder.java`、`index/IndexSchema.java`）

| 字段 | 类型 | 存储 | 分词器 | 用途 |
|---|---|---|---|---|
| `id` `url` `host` | StringField | 是 | 不分词 | 定位与展示 |
| `title` | TextField | 是 | SmartChinese | 主检索字段，boost 3.0 |
| `description` | TextField | 是 | SmartChinese | boost 1.5 |
| `content` | TextField | 是 | SmartChinese | 正文，boost 1.0 |
| `title_cjk` `content_cjk` | TextField | 否 | CJKAnalyzer（二元切分） | 子串/通配/模糊检索 |
| `fetchTime` `depth` `bytes` `noise` `textChars` | StoredField | 是 | — | 结果展示与实验统计 |

- 相似度：`BM25Similarity(k1=1.2, b=0.75)`，可用 `-Dbm25.k1= -Dbm25.b=` 调参对比
- 以 `url` 为主键 `updateDocument` → 重复抓取不会产生重复文档（增量索引）
- 建完 `forceMerge(1)`，减少段数量，便于测体积

### 5.4 查询（`search/SearchService.java`）

| 模式 | 实现 | 特点 |
|---|---|---|
| **智能** auto | `MultiFieldQueryParser` + 自动短语生成 + 多字段加权 | 最接近商业搜索体验；默认 AND，可勾选放宽 |
| **短语** phrase | `PhraseQuery`（slop=1） | 词项相邻，精度高、召回低 |
| **布尔** boolean | 查询语法：`AND/OR/NOT/+/-`、`title:` 字段限定 | 逻辑精确可控 |
| **子串/通配** substring | CJK 二元字段上的短语查询（=`*` 通配） | 不依赖词典，专治分词切错 |
| **模糊** fuzzy | CJK bigram 上的 `FuzzyQuery`（编辑距 1） | 错别字容错，如「倒排索阴」 |

两个关键工程细节：

1. **自动短语生成**：SmartChinese 会把「倒排索引」切成「倒 排 索引」，若逐词 OR 会大量命中单字。
   开启 `setSplitOnWhitespace(true) + setAutoGeneratePhraseQueries(true)` 后，相邻词项合并为短语，精度从「命中全部 18 篇」降到「命中 5 篇」，排序正确。
2. **召回降级**：分词器在建索引与查询时的切分可能不一致（索引把「中文分词」切成 `中文|分|词`，
   查询切成 `中文|分词`），严格查询会零命中。此时自动降级为二元切分子串查询，界面标注「已降级为子串匹配」。

### 5.5 界面（`resources/web/`）

- 首页：Logo + 大搜索框 + 5 个模式 chip + 示例查询 + 索引概况
- 结果页：命中数/耗时/模式、标题高亮、`host › path` 面包屑、摘要高亮、`score/字数/噪声/抓取深度`、**网页快照**、分页
- 右下角「索引与实验数据」抽屉：文档数、索引体积、分词器、BM25 参数、建索引耗时、平均正文/噪声、一键重建索引
- 高亮按**分词词边界**对齐，不会把「搜**索引**擎」里的「索引」误标
- 响应式：≤720px 收窄布局

## 6. 实验结果（本机实测）

### 6.1 索引构建效率（`bench`）

| 文档数 | 总耗时 ms | 单篇 ms | 索引体积 KB | 单篇 KB | 平均正文 |
|---|---|---|---|---|---|
| 5 | 163 | 32.60 | 29.2 | 5.84 | 459 |
| 9 | 157 | 17.44 | 46.4 | 5.15 | 460 |
| 14 | 163 | 11.64 | 67.1 | 4.79 | 471 |
| 18 | 186 | 10.33 | 81.7 | 4.54 | 467 |

**结论**：语料规模在几百篇以内时，建索引耗时由固定开销（JVM/分词词典加载、索引初始化、段合并）主导，
总耗时基本持平（157–186ms）；**单篇成本随规模增大而摊薄**（32.6 → 10.3 ms/篇）。
索引体积随文档数近似线性增长，单篇约 4.5–5.8 KB（含正文字段与二元字段）。

### 6.2 不同查询模式对比（`eval`）

| 查询 | 智能 | 短语 | 布尔 | 子串 | 模糊 |
|---|---|---|---|---|---|
| 倒排索引 | 5 | 5 | 5 | 5 | 8 |
| 中文分词 | 3※ | 3※ | 3※ | 3 | 11 |
| 网页快照 | 3 | 3 | 3 | 3 | 5 |
| Lucene 检索 | 6 | 6※ | 6 | 6 | 6 |
| 爬虫 抓取 | 4 | 5※ | 4 | 5 | 6 |

（※ 表示该次查询由分词检索零命中、自动降级为子串匹配）

**结论**：
- 单关键词、切分一致时，五种模式首条结果相同，差异主要体现在**召回数量**：模糊模式召回最宽（编辑距离扩展），子串/短语最窄。
- 多关键词且要求相邻（短语模式）时召回下降、精度上升；布尔 AND 介于两者之间。
- 查询耗时 3–44 ms（模糊模式因编辑距离自动机开销最大），均在毫秒级；首次查询含索引加载与 JIT，会偏高（约 170ms），服务启动时已做预热。
- **中文分词的切分一致性是影响准确度的首要因素**，比查询模式本身影响更大。

## 7. 目录结构

```
new_bigwork2/
├── pom.xml                  Maven 配置（Lucene 9.11 + jsoup + smartcn，shade 打可执行 jar）
├── run.bat / run.sh         启动脚本（demo / life / real）
├── docs/heritrix.md         Heritrix 原理与配置说明
├── tools/make_seed.py       生成示例站点语料
├── src/main/java/cn/edu/ir/se/
│   ├── App.java             命令行入口
│   ├── Env.java             路径配置（-Ddata.dir= 可改数据目录）
│   ├── crawler/             爬虫、robots、示例站点发布
│   ├── preprocess/          HTML 去噪与正文抽取
│   ├── index/               索引构建、字段约定、元数据
│   ├── search/              查询构造、BM25、摘要高亮
│   └── web/                 HTTP 服务、API、快照
├── src/main/resources/web/  前端（index.html / style.css / app.js）
└── data/
    ├── seed/                示例站点（18 页）
    ├── pages/               抓取的原始网页（快照来源）
    ├── meta.jsonl           抓取元数据
    ├── index/               Lucene 索引
    └── out/                 实验输出（bench/eval CSV）
```

## 8. 常见问题

| 现象 | 原因 / 处理 |
|---|---|
| 控制台中文乱码 | 已修复：Java 输出跟随控制台代码页（中文 Windows 即 GBK）。若手动切到 `chcp 65001`，`run.bat` 会自动补 `-Dfile.encoding=UTF-8` |
| 8080 端口被占用 | `run.bat demo 8081`；或先关掉旧窗口（旧实例会锁住索引文件，`demo` 启动时会提示） |
| 界面能开但检索无结果 | 索引为空，先执行 `demo` 或 `crawl` + `index` |
| 某个中文词搜不到 | 分词器切分不一致，换「子串/通配」模式或看是否触发自动降级 |
| 想换语料目录 | `java -Ddata.dir=my_data -jar target/infoseek.jar ...` |

## 9. 可继续扩展

- 快照页面把站点 CSS 内联，脱离原站点也能保持版式
- 同义词扩展（`SynonymGraphFilter`）与查询改写
- 链接分析（PageRank）与文本相关性融合排序
- 停用词表、自定义词典（提升中文切分一致性）
- 索引压缩与 Filter 缓存（P99 延迟）
