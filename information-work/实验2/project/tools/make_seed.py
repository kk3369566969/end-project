# -*- coding: utf-8 -*-
"""生成本地示例站点（data/seed）：一个中文「信息检索技术笔记」小站。

用途：作为实验的网页集合。页面刻意保留导航栏、侧边栏、相关推荐、页脚、
广告位与评论区等真实网页常见噪声，便于观察预处理（去噪）效果。
"""
import html
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1] / "data" / "seed"

ARTICLES = [
    {
        "slug": "inverted-index",
        "title": "倒排索引：搜索引擎的核心数据结构",
        "desc": "从词典与倒排表出发，讲清倒排索引如何把文档集合组织成可快速检索的结构。",
        "keywords": "倒排索引,词典,倒排表,检索",
        "paragraphs": [
            "倒排索引（Inverted Index）把「文档到词」的正向关系反转成「词到文档」的映射，是搜索引擎能够在上亿网页中毫秒级返回结果的根本原因。一个倒排索引由词典（Term Dictionary）和倒排表（Posting List）两部分组成：词典保存全部词项并支持快速查找，倒排表记录每个词项出现在哪些文档、出现几次、出现在什么位置。",
            "构建倒排索引的典型流程是：先对网页正文分词得到词项序列，再统计每个词项在文档内的词频与位置，最后按词项归并排序写入磁盘。若保存位置信息，就能支持短语查询与邻近查询；若只保存文档编号，索引体积更小，但只能做词项是否存在判断。",
            "倒排表常用的压缩方法包括差值编码（Delta Encoding）与可变字节编码（VByte），以及更紧凑的 PForDelta。由于文档编号在倒排表中是递增的，存储相邻编号的差值而不是编号本身，可以显著降低每个整数所需的比特数。",
            "在 Lucene 中，倒排索引按段（Segment）组织，每个段是一份不可变的索引文件集合。新增文档会写入新段，删除文档只做标记，后台合并策略再把小段合并成大段。这种设计换来的是写入吞吐与并发查询能力，代价是删除的空间回收需要依靠段的合并。"
        ],
    },
    {
        "slug": "chinese-segmentation",
        "title": "中文分词：从词典匹配到统计模型",
        "desc": "中文没有天然词边界，分词质量直接决定检索效果。介绍三类主流分词方法。",
        "keywords": "中文分词,词典,隐马尔可夫,双向最大匹配",
        "paragraphs": [
            "与英文用空格切分单词不同，中文句子是连续的汉字序列，搜索引擎必须先做分词才能建立词项级的倒排索引。分词结果直接影响召回率与准确率：切得太细会产生大量无意义词项，切得太粗又会漏掉用户可能的查询词。",
            "基于词典的分词方法包括正向最大匹配、逆向最大匹配与双向最大匹配。它们实现简单、速度极快，但对未登录词（人名、地名、新词）无能为力，且不同词典会导致切分结果不一致。",
            "基于统计的分词方法把分词看成序列标注问题，常用隐马尔可夫模型（HMM）或条件随机场（CRF），通过大规模语料学习字与字之间成词的概率。这类方法对未登录词更鲁棒，但需要训练语料，且可能切出词典中不存在的词。",
            "Lucene 提供的 SmartChineseAnalyzer 采用词典加 HMM 的混合方案，兼顾速度与准确率；工业界常用 IKAnalyzer、jieba 等分词器。工程上还有一个常用技巧：索引时用细粒度分词提高召回，查询时用粗粒度分词提高准确率。"
        ],
    },
    {
        "slug": "lucene-intro",
        "title": "Lucene 体系结构速览",
        "desc": "Lucene 不是完整的搜索引擎，而是一个高性能的全文检索库，本文梳理它的分层结构。",
        "keywords": "Lucene,索引,检索,Analyzer,Segment",
        "paragraphs": [
            "Lucene 是一个用 Java 编写的高性能全文检索库，它不提供爬虫、不提供界面，只负责「把文本变成索引」和「在索引上做检索」这两件事。搜索引擎、站内搜索、日志分析系统往往以 Lucene 为底层，再自行搭建抓取、预处理与展示层。",
            "从分层看，Lucene 由索引模块（IndexWriter、Segment、Directory）、分析模块（Analyzer、Tokenizer、TokenFilter）、检索模块（IndexSearcher、Query、Collector）与打分模块（Similarity）组成。Directory 抽象了存储介质，既可以是内存，也可以是本地文件系统。",
            "一次检索的流程是：QueryParser 把用户输入解析成 Query 对象树；IndexSearcher 在词典中定位词项、读取倒排表求交集；Collector 收集候选文档并按得分排序；最后取出存储字段（Stored Fields）用于展示摘要。",
            "Lucene 9 要求 JDK 11 及以上，索引文件格式向后兼容性良好。使用中最容易踩的坑是 Analyzer 不一致：建索引与查询必须使用同一套分析链，否则会出现「明明有这个词却搜不到」的问题。"
        ],
    },
    {
        "slug": "tf-idf",
        "title": "TF-IDF 与相关性排序的直觉",
        "desc": "词频与逆文档频率如何共同刻画一个词对文档的重要性。",
        "keywords": "TF-IDF,词频,逆文档频率,权重",
        "paragraphs": [
            "TF-IDF 是信息检索中最经典的词权重计算方法。它的直觉非常朴素：一个词在文档中出现得越多，说明它越能代表这篇文档；但一个词在整个文档集合中出现得越普遍（例如「的」「是」「系统」），它的区分能力就越弱。",
            "词频 TF 通常取原始出现次数，或做对数平滑以抑制长文档的优势；逆文档频率 IDF 定义为 log(N/df)，其中 N 是文档总数，df 是包含该词的文档数。两者相乘得到词项权重，再按余弦相似度与查询向量比较。",
            "TF-IDF 的缺陷在于它假设词之间相互独立，且没有考虑文档长度归一化的细节。此外 IDF 依赖全局统计量，在增量索引中会随时间漂移，需要定期重算或采用近似方案。",
            "尽管如此，TF-IDF 仍然是理解相关性排序的最好入口。现代排序模型 BM25 可以看作 TF-IDF 的饱和化改进版：它对词频做饱和处理，并用参数 b 控制文档长度归一化的强度。"
        ],
    },
    {
        "slug": "bm25",
        "title": "BM25：工业界最常用的排序函数",
        "desc": "BM25 如何在 TF-IDF 基础上引入词频饱和与文档长度归一化。",
        "keywords": "BM25,排序,相似度,参数调优",
        "paragraphs": [
            "BM25（Best Matching 25）是概率检索模型下的一种排序函数，长期作为 Lucene 的默认相似度算法。它在 TF-IDF 的基础上引入了词频饱和与文档长度归一化两个机制，使打分更符合人的相关性判断。",
            "BM25 的核心参数有两个：k1 控制词频饱和的速度，取值通常在 1.2 到 2.0 之间；b 控制文档长度归一化的强度，b=0 表示完全不考虑长度，b=1 表示完全按长度归一化，常用 0.75。参数需要针对语料特点调优，长文档为主的语料通常需要更大的 b。",
            "与 TF-IDF 相比，BM25 的打分具有明确上界，词频再高也不会无限放大得分，从而避免关键词堆砌带来的作弊空间。这也是它比朴素 TF-IDF 更稳健的原因。",
            "在 Lucene 中可以通过 BM25Similarity(k1, b) 自定义参数，并通过实验对比不同参数下的排序结果。对于中文语料，由于分词粒度较细，k1 取小一些往往效果更好。"
        ],
    },
    {
        "slug": "web-crawler",
        "title": "网页爬虫的基本原理与工程约束",
        "desc": "广度优先遍历、URL 去重、抓取礼貌性与抓取策略。",
        "keywords": "爬虫,广度优先,URL去重,抓取策略",
        "paragraphs": [
            "网页爬虫（Crawler）从一组种子 URL 出发，下载页面、抽取其中的链接、把新链接加入待抓取队列，如此循环往复。最常用的遍历策略是广度优先（BFS），它倾向于先抓取距离种子较近的页面，有利于在有限预算下拿到较完整的站点结构。",
            "URL 去重是爬虫的第一道工程约束。需要先把 URL 规范化：去掉片段标识、统一大小写、补全默认路径、剔除会话参数，再用哈希集合或布隆过滤器判重。良好的规范化能避免同一页面被反复抓取。",
            "抓取礼貌性同样重要：应当遵守 robots.txt 协议、控制并发数与抓取间隔、设置合理的 User-Agent 并在被拒绝时退让。对目标站点造成压力的爬虫不仅不道德，也容易被封禁。",
            "工程上还需要处理字符集识别、重定向、超时重试、内容类型过滤等问题。常见做法是只抓取 Content-Type 为 text/html 的响应，并限制单页最大字节数，避免误抓大文件拖垮队列。"
        ],
    },
    {
        "slug": "heritrix",
        "title": "Heritrix：互联网档案馆的开源抓取工具",
        "desc": "Heritrix 的体系结构与关键配置项，以及它在实验中的定位。",
        "keywords": "Heritrix,抓取,配置,归档",
        "paragraphs": [
            "Heritrix 是 Internet Archive 主导开发的开源网页抓取工具，以「完整、可复现地归档网页」为目标。它用 Java 编写，采用模块化的处理器链（Processor Chain）设计，每个处理器负责 URL 规范化、DNS 解析、robots 判定、下载、抽取链接中的一个环节。",
            "Heritrix 的抓取作业由 Crawl Order 描述，核心配置包括种子列表（seeds）、抓取范围（scope）、最大字节数、抓取礼貌性参数与存储布局。抓取结果默认按 ARC/WARC 归档格式保存，便于长期保存与回放。",
            "在本实验中，Heritrix 用于理解抓取工具的基本原理与配置方式；为了让实验链路可以在单机上快速复现，项目内同时实现了一个轻量级爬虫，遵循同样的同站约束、深度限制与 robots 协议。",
            "Heritrix 的缺点是配置较重、启动成本高，适合大规模归档任务而非小规模实验。若只是抓取几百个页面用于建索引实验，轻量爬虫配合 Jsoup 解析往往更高效。"
        ],
    },
    {
        "slug": "robots",
        "title": "robots.txt 协议与爬虫礼貌性",
        "desc": "robots.txt 的语法规则，以及爬虫应当如何遵守。",
        "keywords": "robots.txt,协议,Disallow,爬虫礼貌",
        "paragraphs": [
            "robots.txt 是放置在站点根目录下的纯文本文件，用来告诉爬虫哪些路径可以抓取、哪些不可以。它并非强制性的技术限制，而是站点与爬虫之间的君子协定，遵守它既是法律风险的规避，也是对站点资源的尊重。",
            "文件由若干分组构成，每组以 User-agent 开头，后跟 Allow 与 Disallow 规则。规则按前缀匹配，多条规则同时命中时通常采用最长匹配优先：更具体的规则覆盖更宽泛的规则。Crawl-delay 用于建议抓取间隔。",
            "爬虫实现上，通常会按 host 缓存 robots.txt，解析出针对自身 User-agent 或通配 * 的规则集合，再对每个待抓取 URL 的路径做匹配判断。若 robots.txt 返回 404，一般视为全部允许；若返回 5xx，则应保守暂停抓取。",
            "除 robots.txt 外，礼貌性还包括：限制单位时间请求数、遵守 Retry-After、在夜间低峰抓取、对同一 host 串行化请求。这些细节决定了爬虫能否长期稳定运行。"
        ],
    },
    {
        "slug": "preprocessing",
        "title": "网页预处理：正文抽取与噪声去除",
        "desc": "原始网页中充斥着导航、广告与页脚，预处理要做的就是把它们剥掉。",
        "keywords": "预处理,正文抽取,去噪,HTML解析",
        "paragraphs": [
            "爬虫抓到的原始网页是完整的 HTML，其中真正的正文往往只占很小一部分，其余是导航栏、侧边栏、广告位、相关推荐、版权页脚与评论区。若不去噪直接建索引，倒排表会被大量重复的模板文本污染，检索精度明显下降。",
            "基于 DOM 的去噪方法最直接：先移除 script、style、iframe、form 等非正文节点，再按标签语义去掉 nav、header、footer、aside，最后用 CSS 类名黑名单（如 nav、sidebar、ad、comment）清理模板区块。",
            "更进一步的做法是正文容器识别：在 article、main、#content、.post 等候选容器中选择文本最长的作为正文，或使用基于文本密度的算法（如 Readability）自动判断。对新闻类页面，这类方法的效果通常好于纯标签规则。",
            "去噪效果可以用「噪声占比」量化，即被丢弃文本长度与原始全文长度之比。实验中可以观察到：模板越重的站点，噪声占比越高，预处理带来的索引体积下降也越明显。"
        ],
    },
    {
        "slug": "snapshot",
        "title": "网页快照：为什么搜索引擎要保存副本",
        "desc": "快照的作用、实现方式与存储代价。",
        "keywords": "网页快照,缓存,存档,原始页面",
        "paragraphs": [
            "网页快照是搜索引擎在抓取时保存的页面副本。当原网页无法访问、内容已被修改或需要保留抓取时刻的证据时，用户仍然可以通过快照看到当时的内容。对搜索结果而言，快照既提升了可用性，也是一种可信度的体现。",
            "实现上，快照通常保存抓取时刻的原始 HTML，并在展示时注入 base 标签修正相对链接、剥离脚本以避免跳转与追踪，同时加上一条标识抓取时间的横幅。由于快照是静态副本，页面中的动态内容与交互功能会失效。",
            "存储代价是快照面临的主要问题：原始 HTML 的体积往往是抽取后正文的十倍以上。常见折中方案是只对高价值页面保存完整快照，其余页面仅保存正文，或对快照做压缩与去重。",
            "在检索系统中，快照与索引是两条独立的存储链路：索引保存词项与位置，快照保存原文。检索命中后，界面通过文档编号回查快照存储，这也是「搜索结果 + 网页快照」这一组合的实现基础。"
        ],
    },
    {
        "slug": "boolean-retrieval",
        "title": "布尔检索模型：精确但生硬",
        "desc": "AND、OR、NOT 的组合语义，以及布尔模型的优缺点。",
        "keywords": "布尔检索,AND,OR,NOT,查询语法",
        "paragraphs": [
            "布尔检索模型把查询表达为词项的布尔组合：AND 表示同时包含，OR 表示包含任意一个，NOT 表示排除。文档要么完全满足查询条件被召回，要么完全不召回，不存在「部分相关」的中间状态。",
            "布尔模型的优点是语义精确、结果可解释，适合专利检索、法律文书检索等对查全查准要求严格的场景。它也便于实现：在倒排表上做归并求交、求并、求差即可，工程复杂度低。",
            "缺点是缺乏排序能力：满足条件的一百篇文档在模型看来同等相关。此外用户很难构造出恰到好处的布尔表达式，条件写宽了噪声大，写窄了可能一条结果都没有，这就是所谓的「布尔查询的脆弱性」。",
            "现代搜索引擎通常把布尔模型作为底层能力保留（支持 AND/OR/NOT 语法），但在默认路径上使用带打分的概率模型或向量模型，从而兼顾精确控制与相关性排序。"
        ],
    },
    {
        "slug": "vsm",
        "title": "向量空间模型与余弦相似度",
        "desc": "把文档与查询都表示为向量，用夹角衡量相关性。",
        "keywords": "向量空间模型,余弦相似度,权重,检索模型",
        "paragraphs": [
            "向量空间模型（VSM）把每篇文档表示成一个高维向量，每一维对应词典中的一个词项，分量的取值是该词项的权重（通常用 TF-IDF）。查询同样被表示成向量，两者的相关性用夹角余弦衡量。",
            "余弦相似度的好处是对文档长度不敏感：长文档与短文档只要用词分布相近，夹角就小。计算时只需考虑查询中出现的词项对应的维度，因此实际计算是稀疏向量上的点积，效率可以接受。",
            "VSM 的局限在于它假设词项相互独立，无法表达「同义词」与「一词多义」，也无法捕捉词序信息。此外高维稀疏向量在语料规模变大后，存储与计算成本都会上升。",
            "尽管如此，VSM 仍然是理解现代语义检索的基石：词向量（Word2Vec）、文档向量（BERT）本质上都是把文档映射到低维稠密空间，再用内积或余弦衡量相似度，思路一脉相承。"
        ],
    },
    {
        "slug": "pagerank",
        "title": "PageRank：用链接投票决定网页重要性",
        "desc": "链接分析如何为网页赋予与查询无关的全局重要性。",
        "keywords": "PageRank,链接分析,权威性,图算法",
        "paragraphs": [
            "PageRank 的核心思想是「被更多重要页面链接的页面更重要」。它把整个 Web 看作有向图，节点是页面、边是超链接，通过迭代计算为每个页面分配一个全局重要性分数。",
            "计算时，每个页面把自己的分数平均分配给它的出链页面，再对所有入链求和。为避免悬挂节点与循环链接导致分数不收敛，引入了阻尼系数 d（通常取 0.85）与随机跳转项，使迭代过程满足马尔可夫链的平稳分布条件。",
            "PageRank 与查询无关，属于全局先验；实际排序时通常把它与查询相关的文本得分加权融合。这样既保证了权威性，又保证了主题相关性，是早期 Google 相对同期搜索引擎的关键差异。",
            "PageRank 的工程挑战在于规模：数十亿节点、上百亿边的图迭代收敛需要分布式计算框架支持。此外链接作弊（链接农场）会污染分数，需要配合反作弊策略使用。"
        ],
    },
    {
        "slug": "query-expansion",
        "title": "查询扩展与同义词：让查询更懂用户",
        "desc": "同义词、伪相关反馈与查询改写如何提高召回率。",
        "keywords": "查询扩展,同义词,伪相关反馈,召回率",
        "paragraphs": [
            "用户输入的查询往往很短，且用词与网页正文不一致。查询扩展通过补充同义词、上下位词或相关词，把「汽车」扩展成「汽车 OR 轿车 OR 机动车」，从而提高召回率。",
            "最简单的做法是维护一张同义词表，在分析阶段用 SynonymGraphFilter 把同义词映射到同一个词项。这种方式可控、可解释，但覆盖面受限于人工维护的词表规模。",
            "伪相关反馈（Pseudo Relevance Feedback）则利用初次检索的前若干条结果，从中抽取高频词项加入查询再检索一次。它不需要人工标注，在语料较大的场景下效果稳定，但存在查询漂移的风险。",
            "现代做法更多依赖词向量与预训练语言模型做语义扩展，能够处理「换一种说法」的情况，代价是推理成本上升，且可解释性变差。工程上常用混合策略：先做同义词扩展兜底，再用语义模型重排。"
        ],
    },
    {
        "slug": "evaluation",
        "title": "搜索引擎效果评价：准确率、召回率与 NDCG",
        "desc": "如何用可量化的指标判断一个检索系统好不好。",
        "keywords": "评价指标,准确率,召回率,NDCG,人工评定",
        "paragraphs": [
            "评价检索系统需要标准答案：一组查询，以及每个查询对应的相关文档集合。基于此可以计算准确率（Precision，返回结果中相关文档的比例）与召回率（Recall，相关文档被返回的比例），二者往往此消彼长。",
            "F1 值把准确率与召回率调和平均，用于单一数值比较。对于强调排序质量的场景，还需要考虑相关文档出现在第几位，这时使用平均精度均值（MAP）或归一化折损累计增益（NDCG）。",
            "NDCG 的核心是折损：排在前面的相关结果权重高，排在后面的权重按对数衰减。它适合多级相关性标注（非常相关、相关、不相关），与真实用户对搜索结果的感受更接近。",
            "在课程实验中，更现实的做法是人工评定：对若干查询，逐条判断前十条结果的标题与摘要是否与查询意图相关，统计准确率并给出定性结论。这也是检验不同查询模式差异的最直接方式。"
        ],
    },
    {
        "slug": "index-compression",
        "title": "索引压缩与检索性能优化",
        "desc": "倒排表的压缩编码、跳表与缓存策略如何影响查询延迟。",
        "keywords": "索引压缩,差值编码,跳表,缓存",
        "paragraphs": [
            "倒排索引的规模往往远大于原始文本，原因是每个词项都要保存文档编号序列。压缩的目标是在不损失查询能力的前提下减少存储与 I/O：文档编号用差值编码，词频用可变字节编码，位置信息则按需保留。",
            "跳表（Skip List）是加速倒排表求交的经典结构：在长倒排表中每隔若干文档设置一个跳转指针，做交集时可以跳过大量不可能命中的区间，把复杂度从线性降低到接近对数级。",
            "查询性能还受缓存影响：词典常驻内存，热点倒排表放在页缓存中；段合并会把随机读变成顺序读，从而提升吞吐。过小的段会导致文件句柄过多，过大的段会让增量更新变慢，需要权衡。",
            "工程上常用的调优手段包括：调整 IndexWriter 的 RAMBufferSizeMB、控制段合并策略、对只读索引使用 MMapDirectory、在查询侧使用 Filter 缓存。指标上应关注 P99 延迟而非平均值。"
        ],
    },
]

NAV = """
<header class="site-header">
  <div class="logo">信息检索技术笔记</div>
  <nav class="main-nav">
    <a href="index.html">首页</a>
    <a href="inverted-index.html">索引原理</a>
    <a href="chinese-segmentation.html">中文处理</a>
    <a href="web-crawler.html">抓取工具</a>
    <a href="evaluation.html">效果评价</a>
    <a href="about.html">关于本站</a>
  </nav>
  <div class="search-mini"><input type="text" placeholder="站内搜索"><button>搜索</button></div>
</header>
"""

SIDEBAR = """
<aside class="sidebar">
  <div class="widget">
    <h3>热门文章</h3>
    <ul>
      <li><a href="inverted-index.html">倒排索引的核心思想</a></li>
      <li><a href="bm25.html">BM25 参数怎么调</a></li>
      <li><a href="web-crawler.html">爬虫的礼貌性</a></li>
      <li><a href="snapshot.html">网页快照有什么用</a></li>
    </ul>
  </div>
  <div class="widget ad">
    <div class="ad-title">广告位</div>
    <p>零基础转行数据分析，30 天项目实战训练营，扫码咨询。</p>
  </div>
  <div class="widget">
    <h3>标签云</h3>
    <p class="tags">Lucene 分词 索引 排序 爬虫 评价 压缩 快照</p>
  </div>
</aside>
"""

FOOTER = """
<footer class="site-footer">
  <div class="footer-links">
    <a href="about.html">关于我们</a> | <a href="about.html">联系方式</a> |
    <a href="about.html">版权声明</a> | <a href="about.html">友情链接</a>
  </div>
  <p class="copyright">© 2026 信息检索技术笔记 · 本站内容仅用于课程实验演示 · 京ICP备00000000号</p>
</footer>
"""

COMMENTS = """
<section class="comments">
  <h3>读者评论（3）</h3>
  <div class="comment"><span class="who">路人甲：</span>写得很清楚，收藏了，期待下一篇。</div>
  <div class="comment"><span class="who">匿名用户：</span>请问倒排表压缩那段有没有代码示例？</div>
  <div class="comment"><span class="who">学生：</span>刚好在做实验报告，太及时了。</div>
  <div class="comment-form"><textarea placeholder="说点什么…"></textarea><button>发表评论</button></div>
</section>
"""

PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{title} - 信息检索技术笔记</title>
<meta name="description" content="{desc}">
<meta name="keywords" content="{keywords}">
<link rel="stylesheet" href="site.css">
</head>
<body>
{nav}
<div class="layout">
  <main class="article">
    <div class="breadcrumb"><a href="index.html">首页</a> › <a href="index.html">技术笔记</a> › {short}</div>
    <h1>{title}</h1>
    <div class="meta">作者：站长 · 发布于 2026-10-{day} · 阅读 {reads} · 分类：信息检索</div>
    {body}
    <div class="prev-next"><a href="index.html">← 返回目录</a></div>
    {comments}
  </main>
  {sidebar}
</div>
{footer}
</body>
</html>
"""


def build_article(a, day, reads):
    body = "".join("<p>%s</p>\n" % html.escape(p) for p in a["paragraphs"])
    body += '<blockquote>小结：%s 是理解搜索引擎内部机制的重要一环，建议结合索引结构与检索流程一起理解。</blockquote>' % html.escape(a["title"].split("：")[0])
    return PAGE.format(
        title=html.escape(a["title"]),
        desc=html.escape(a["desc"]),
        keywords=html.escape(a["keywords"]),
        nav=NAV,
        sidebar=SIDEBAR,
        footer=FOOTER,
        comments=COMMENTS,
        short=html.escape(a["title"].split("：")[0]),
        day=day,
        reads=reads,
        body=body,
    )


INDEX = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>信息检索技术笔记 - 首页</title>
<meta name="description" content="面向信息检索课程的技术笔记站点，覆盖倒排索引、中文分词、排序模型、爬虫与效果评价。">
<meta name="keywords" content="信息检索,倒排索引,中文分词,搜索引擎,Lucene">
<link rel="stylesheet" href="site.css">
</head>
<body>
{nav}
<div class="layout">
  <main class="article">
    <h1>信息检索技术笔记</h1>
    <p class="intro">这个站点收录了我在学习搜索引擎过程中整理的笔记，从倒排索引的数据结构，到中文分词、相关性排序、网页抓取与效果评价，尽量用可验证的例子把原理讲清楚。</p>
    <h2>全部文章</h2>
    <ul class="post-list">
{items}
    </ul>
  </main>
  {sidebar}
</div>
{footer}
</body>
</html>
"""

ABOUT = """<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>关于本站 - 信息检索技术笔记</title>
<meta name="description" content="关于信息检索技术笔记站点：内容范围、更新频率与联系方式。">
<link rel="stylesheet" href="site.css"></head>
<body>
{nav}
<div class="layout">
  <main class="article">
    <h1>关于本站</h1>
    <p>本站是一个个人技术笔记站点，内容围绕信息检索与搜索引擎展开，包括倒排索引、中文分词、检索模型、网页抓取、网页快照与效果评价等主题。</p>
    <p>所有文章均为学习过程中的整理与总结，代码示例以 Java 与 Lucene 为主。若发现错误，欢迎通过页面底部的方式反馈。</p>
    <p>本站不提供商业服务，也不收集访客信息。</p>
  </main>
  {sidebar}
</div>
{footer}
</body>
</html>
"""

CSS = """
body{margin:0;font-family:-apple-system,"Microsoft YaHei",sans-serif;color:#333;background:#f6f7f9;line-height:1.75}
a{color:#1a56b8;text-decoration:none}
.site-header{display:flex;align-items:center;gap:24px;padding:14px 32px;background:#fff;border-bottom:1px solid #e6e8ec;flex-wrap:wrap}
.logo{font-size:20px;font-weight:700;color:#12326b}
.main-nav a{margin-right:16px;color:#555;font-size:14px}
.search-mini input{border:1px solid #dcdfe6;border-radius:4px;padding:5px 8px;font-size:13px}
.search-mini button{border:0;background:#1a56b8;color:#fff;border-radius:4px;padding:6px 12px;font-size:13px}
.layout{display:flex;gap:24px;max-width:1080px;margin:24px auto;padding:0 20px;align-items:flex-start}
.article{flex:1;background:#fff;padding:28px 34px;border:1px solid #e6e8ec;border-radius:6px;min-width:0}
.article h1{font-size:26px;margin:8px 0 10px;color:#12326b}
.article h2{font-size:19px;margin-top:28px}
.meta{color:#8a919c;font-size:13px;margin-bottom:18px}
.breadcrumb{font-size:13px;color:#8a919c}
.article p{margin:14px 0;font-size:15.5px}
.article blockquote{margin:20px 0;padding:12px 16px;background:#f2f6ff;border-left:3px solid #1a56b8;color:#41506b;font-size:14.5px}
.intro{color:#555;font-size:16px}
.post-list{list-style:none;padding:0}
.post-list li{padding:14px 0;border-bottom:1px dashed #e6e8ec}
.post-list li a{font-size:16.5px;font-weight:600;display:block;margin-bottom:4px}
.post-list li span{color:#7b8391;font-size:13.5px}
.sidebar{width:260px;flex-shrink:0}
.widget{background:#fff;border:1px solid #e6e8ec;border-radius:6px;padding:16px 18px;margin-bottom:16px}
.widget h3{margin:0 0 10px;font-size:15px;color:#12326b}
.widget ul{margin:0;padding-left:18px;font-size:14px}
.widget li{margin:6px 0}
.widget.ad{background:#fffdf3;border-color:#f0e3bc}
.ad-title{font-size:12px;color:#a08b4d;margin-bottom:6px}
.tags{color:#7b8391;font-size:13.5px}
.comments{margin-top:32px;border-top:1px solid #e6e8ec;padding-top:18px}
.comments h3{font-size:16px}
.comment{font-size:14px;padding:8px 0;border-bottom:1px dashed #eef0f3;color:#555}
.comment .who{color:#12326b;font-weight:600}
.comment-form{margin-top:12px}
.comment-form textarea{width:100%;height:64px;border:1px solid #dcdfe6;border-radius:4px;padding:8px;font-family:inherit;font-size:13.5px}
.comment-form button{margin-top:8px;border:0;background:#1a56b8;color:#fff;border-radius:4px;padding:7px 16px;font-size:13.5px}
.site-footer{max-width:1080px;margin:20px auto 40px;padding:18px 20px;color:#8a919c;font-size:13px;text-align:center}
.footer-links a{color:#8a919c}
.prev-next{margin-top:26px;font-size:14px}
"""


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / "site.css").write_text(CSS.strip(), encoding="utf-8")

    items = []
    for i, a in enumerate(ARTICLES):
        day = (i % 28) + 1
        reads = 300 + i * 137
        (ROOT / (a["slug"] + ".html")).write_text(
            build_article(a, "%02d" % day, reads), encoding="utf-8")
        items.append(
            '      <li><a href="%s.html">%s</a><span>%s</span></li>'
            % (a["slug"], html.escape(a["title"]), html.escape(a["desc"])))

    (ROOT / "index.html").write_text(
        INDEX.format(nav=NAV, sidebar=SIDEBAR, footer=FOOTER, items="\n".join(items)),
        encoding="utf-8")
    (ROOT / "about.html").write_text(
        ABOUT.format(nav=NAV, sidebar=SIDEBAR, footer=FOOTER), encoding="utf-8")

    print("已生成 %d 个页面到 %s" % (len(ARTICLES) + 2, ROOT))


if __name__ == "__main__":
    main()
