# Heritrix：原理、配置与本项目的关系

实验要求提到「了解抓取工具 Heritrix 的基本原理，并能根据需求配置该工具」。
本文件记录 Heritrix 的关键概念与配置方法，并说明本项目为什么另外实现了一个轻量爬虫。

## 1. Heritrix 是什么

Heritrix 是 Internet Archive 主导开发的开源网页抓取工具（Java 实现，Apache License 2.0），
目标是**完整、可复现地归档网页**，因此它的默认行为偏向「抓全、存原始、可回放」，
而不是「抓得快」。

核心概念：

| 概念 | 说明 |
|---|---|
| Crawl Order | 一次抓取作业的完整描述（XML），即 `order.xml` |
| Crawl Controller | 作业调度器，负责启动/停止/暂停抓取 |
| Frontier | 待抓取 URL 队列，按优先级调度，负责去重与礼貌性控制 |
| Processor Chain | 处理器链：URL 规范化 → DNS → robots 判定 → 抓取 → 链接抽取 → 归档写入 |
| Scope | 抓取范围判定，决定一个链接是否属于本次作业 |
| ARC / WARC | 归档文件格式，一个文件打包多个抓取响应 |

## 2. 安装与启动

```bash
# 下载 heritrix-3.4.x.zip 后解压，进入目录
cd heritrix-3.4.0
# 启动管理控制台（默认 https://localhost:8443）
bin/heritrix --admin=admin:admin
```

浏览器打开 `https://localhost:8443`，进入 *Jobs → Create* 创建作业。

## 3. 关键配置（order.xml）

创建作业时可选择基于已有 profile（如 `default`），随后编辑 `order.xml`。常用改动如下。

### 3.1 种子列表

```xml
<bean id="seeds" class="org.archive.crawler.postprocessor.Seeds">
  <property name="seedsfile">
    <bean class="org.archive.spring.ConfigFile">
      <property name="path" value="seeds.txt"/>
    </bean>
  </property>
</bean>
```

`seeds.txt` 每行一个 URL：

```
http://127.0.0.1:8765/
https://example.com/index.html
```

### 3.2 抓取范围（Scope）

```xml
<bean id="scope" class="org.archive.modules.deciderules.DecideRuleSequence">
  <property name="rules">
    <list>
      <!-- 只抓同一主机 -->
      <bean class="org.archive.modules.deciderules.OnSameDomainDecideRule"/>
      <!-- 深度不超过 2 -->
      <bean class="org.archive.modules.deciderules.PathDepthDecideRule">
        <property name="maxPathDepth" value="2"/>
      </bean>
      <!-- 排除二进制资源 -->
      <bean class="org.archive.modules.deciderules.MatchesListRegexDecideRule">
        <property name="decision" value="REJECT"/>
        <property name="regexList">
          <list>
            <value>.*\.(jpg|png|gif|css|js|zip|pdf|mp4)$</value>
          </list>
        </property>
      </bean>
    </list>
  </property>
</bean>
```

### 3.3 抓取规模与礼貌性

```xml
<!-- 单页最大字节数 -->
<bean id="maxBytesDownload" class="org.archive.modules.fetcher.FetchHTTP">
  <property name="maxBytesDownload" value="2000000"/>
</bean>

<!-- 每主机并发与延迟 -->
<bean id="politeness" class="org.archive.crawler.framework.CrawlController">
  <property name="maxToeThreads" value="25"/>
</bean>
```

配合 `robots.txt` 遵循（默认开启 `ObeyRobotsPolicy`）与 `Crawl-delay`，
可显著降低对目标站点的压力。

### 3.4 运行与查看结果

- *Jobs → (作业) → Launch*：启动抓取
- *Jobs → (作业) → Reports → Crawl Report*：查看已抓页数、字节数、错误分布
- 归档文件位于 `jobs/<job-name>/warcs/`（默认 WARC）

## 4. 与本项目轻量爬虫的对照

| 能力 | Heritrix | 本项目 `Crawler` |
|---|---|---|
| 遍历策略 | Frontier（可配置优先级） | BFS + 队列 |
| robots.txt | 内置完整实现 | 简化实现（User-agent 分组 + 最长匹配） |
| 去重 | URL + 内容摘要（可配置） | URL 规范化 + 正文 SHA-1 |
| 存储格式 | ARC / WARC | UTF-8 HTML 文件 + `meta.jsonl` |
| 部署成本 | 重（需控制台、profile、JVM 调参） | 极轻（单 jar，一条命令） |
| 适合场景 | 大规模归档、长期保存 | 课程实验、几百页规模快速建索引 |

**为什么实验里不用 Heritrix 走完整链路？**
Heritrix 输出 WARC，需要额外的解析步骤才能进入 Lucene 索引；而课程实验更关注
「抓取 → 预处理 → 索引 → 检索」的完整链路与可对比的实验数据。
因此 Heritrix 用于理解抓取原理与配置，本项目爬虫用于跑通并量化整条链路。

## 5. 如果要把 Heritrix 接入本项目

1. 用 Heritrix 抓取并得到 WARC；
2. 用 `org.archive:heritrix-commons` 的 WARC 读取器逐条取出 `response` 记录；
3. 把 HTML 写入 `data/pages/<sha1(url)>.html`，并向 `data/meta.jsonl` 追加
   `{"id":..,"url":..,"title":..,"host":..,"status":200,"fetchTime":..,"depth":0,"bytes":..}`；
4. 执行 `java -jar infoseek.jar index --rebuild`。

索引与检索部分无需任何改动 —— 这也是本项目把「抓取」与「索引」解耦的意义所在。
