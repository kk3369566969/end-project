package cn.edu.ir.se;

import cn.edu.ir.se.crawler.Crawler;
import cn.edu.ir.se.crawler.SeedSiteServer;
import cn.edu.ir.se.index.IndexBuilder;
import cn.edu.ir.se.search.Hit;
import cn.edu.ir.se.search.QueryMode;
import cn.edu.ir.se.search.Result;
import cn.edu.ir.se.search.SearchService;
import cn.edu.ir.se.util.Log;
import cn.edu.ir.se.util.Util;
import cn.edu.ir.se.web.WebServer;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * 程序入口。子命令：
 * <pre>
 *   demo    一键演示：发布示例站点 → 抓取 → 建索引 → 启动搜索界面
 *   crawl   抓取网页（可指定真实站点种子）
 *   index   对已抓取页面建立/更新索引
 *   serve   启动搜索界面
 *   search  命令行检索（便于人工评定结果质量）
 *   eval    多查询 × 多模式的批量对比实验，输出 CSV
 *   bench   索引构建效率实验（不同网页规模），输出 CSV
 *   stats   查看当前索引统计
 * </pre>
 */
public final class App {

    public static void main(String[] args) throws Exception {
        // 输出编码不写死，跟随控制台代码页（Windows 上 JDK 会取 sun.stdout.encoding）：
        //   cmd 默认 936(GBK)  -> 输出 GBK，中文正常
        //   chcp 65001         -> 输出 UTF-8，与终端一致
        // 之前写死 UTF-8，而 cmd 仍按 GBK 解码，才出现「绀轰緥」这类乱码。

        if (args.length == 0) {
            printHelp();
            return;
        }
        String cmd = args[0].toLowerCase(Locale.ROOT);
        Map<String, String> opt = parseOptions(args, 1);

        switch (cmd) {
            case "demo" -> demo(opt);
            case "crawl" -> crawl(opt);
            case "index" -> index(opt);
            case "serve" -> serve(opt);
            case "search" -> search(opt);
            case "eval" -> eval(opt);
            case "bench" -> bench(opt);
            case "stats" -> stats();
            case "help", "-h", "--help" -> printHelp();
            default -> {
                System.out.println("未知命令：" + cmd);
                printHelp();
            }
        }
    }

    // ------------------------------------------------------------------ demo

    private static void demo(Map<String, String> opt) throws Exception {
        int uiPort = intOpt(opt, "port", 8080);
        int seedPort = intOpt(opt, "seed-port", 8765);
        String host = opt.getOrDefault("host", "127.0.0.1");
        boolean fresh = !"false".equals(opt.getOrDefault("fresh", "true"));

        if (fresh) {
            resetCorpus();
        }
        SeedSiteServer.start(seedPort);

        Crawler.Options cop = new Crawler.Options();
        cop.seeds = List.of("http://127.0.0.1:" + seedPort + "/index.html");
        cop.maxPages = intOpt(opt, "max", 80);
        cop.maxDepth = intOpt(opt, "depth", 2);
        cop.delayMs = intOpt(opt, "delay", 40);
        cop.respectRobots = false;
        new Crawler(cop).run();

        IndexBuilder.build(true);

        SearchService search = new SearchService();
        WebServer.start(host, uiPort, search);
        System.out.println("提示：浏览器打开上面的地址即可检索；Ctrl+C 结束。");
    }

    // ----------------------------------------------------------------- crawl

    private static void crawl(Map<String, String> opt) throws Exception {
        List<String> seeds = new ArrayList<>();
        String seedsArg = opt.getOrDefault("seeds", opt.getOrDefault("_pos", ""));
        for (String s : seedsArg.split("[,\\s]+")) {
            if (!s.isBlank()) {
                seeds.add(s);
            }
        }
        if (seeds.isEmpty()) {
            System.out.println("用法：java -jar infoseek.jar crawl --seeds=https://example.com/[,https://...] "
                    + "[--max=100] [--depth=2] [--delay=150]");
            return;
        }
        Crawler.Options cop = new Crawler.Options();
        cop.seeds = seeds;
        cop.maxPages = intOpt(opt, "max", 100);
        cop.maxDepth = intOpt(opt, "depth", 2);
        cop.delayMs = intOpt(opt, "delay", 150);
        cop.respectRobots = !"false".equals(opt.getOrDefault("robots", "true"));
        new Crawler(cop).run();
    }

    // ----------------------------------------------------------------- index

    private static void index(Map<String, String> opt) throws Exception {
        boolean rebuild = opt.containsKey("rebuild") && !"false".equals(opt.get("rebuild"));
        IndexBuilder.BuildReport r = IndexBuilder.build(rebuild);
        System.out.printf("索引目录：%s%n", Env.INDEX);
        System.out.printf("文档数 %d / 耗时 %d ms / 体积 %s / 平均正文 %.0f 字 / 平均噪声 %.1f%%%n",
                r.docs(), r.millis(), Util.humanSize(r.indexBytes()),
                r.avgTextChars(), r.avgNoise() * 100);
    }

    // ----------------------------------------------------------------- serve

    private static void serve(Map<String, String> opt) throws Exception {
        int port = intOpt(opt, "port", 8080);
        String host = opt.getOrDefault("host", "127.0.0.1");
        SearchService search = new SearchService();
        if (!search.ready()) {
            Log.warn("索引为空，页面可打开但检索无结果。可先执行：demo 或 crawl + index");
        }
        WebServer.start(host, port, search);
    }

    // ---------------------------------------------------------------- search

    private static void search(Map<String, String> opt) throws Exception {
        String q = opt.getOrDefault("_pos", opt.getOrDefault("q", ""));
        if (q.isBlank()) {
            System.out.println("用法：java -jar infoseek.jar search \"查询词\" "
                    + "[--mode=auto|phrase|boolean|substring|fuzzy] [--size=10]");
            return;
        }
        QueryMode mode = QueryMode.of(opt.getOrDefault("mode", "auto"));
        int size = intOpt(opt, "size", 10);
        boolean and = !opt.containsKey("or");

        try (SearchService search = new SearchService()) {
            Result r = search.search(q, mode, 1, size, and);
            System.out.printf("%n查询「%s」  模式=%s(%s)  命中=%d  用时=%dms%n",
                    r.query(), r.mode().label(), r.mode().code(), r.total(), r.tookMs());
            System.out.println("Lucene 查询：" + r.luceneQuery());
            if (r.fallback()) {
                System.out.println("提示：分词结果零命中，已自动降级为二元切分子串查询");
            }
            if (r.error() != null) {
                System.out.println("错误：" + r.error());
                return;
            }
            int rank = 0;
            for (Hit h : r.hits()) {
                rank++;
                System.out.printf("%n[%d] score=%.4f  %s%n", rank, h.score(), plain(h.title()));
                System.out.println("    " + h.url());
                System.out.println("    " + plain(h.snippet()));
            }
            System.out.println();
        }
    }

    // ------------------------------------------------------------------ eval

    private static void eval(Map<String, String> opt) throws Exception {
        String queries = opt.getOrDefault("queries", "");
        if (queries.isBlank()) {
            System.out.println("用法：java -jar infoseek.jar eval --queries=\"倒排索引|中文分词|网页快照\"");
            return;
        }
        Util.ensureDir(Env.OUT);
        Path csv = Env.OUT.resolve("eval-" + System.currentTimeMillis() + ".csv");
        StringBuilder sb = new StringBuilder("\uFEFF查询,模式,命中数,降级,首条标题,首条URL,首条得分,耗时ms\n");
        System.out.printf("%n%-14s %-10s %6s %8s  %s%n", "查询", "模式", "命中", "耗时ms", "首条结果");
        System.out.println("-".repeat(96));

        try (SearchService search = new SearchService()) {
            for (String q : queries.split("\\|")) {
                String query = q.trim();
                if (query.isEmpty()) {
                    continue;
                }
                for (QueryMode mode : QueryMode.values()) {
                    Result r = search.search(query, mode, 1, 10, true);
                    String topTitle = r.hits().isEmpty() ? "" : plain(r.hits().get(0).title());
                    String topUrl = r.hits().isEmpty() ? "" : r.hits().get(0).url();
                    String topScore = r.hits().isEmpty() ? ""
                            : String.format(Locale.ROOT, "%.4f", r.hits().get(0).score());
                    System.out.printf("%-14s %-10s %6d %8d  %s%n", query, mode.label(), r.total(), r.tookMs(),
                            topTitle.length() > 42 ? topTitle.substring(0, 42) + "…" : topTitle);
                    sb.append(csv(query)).append(',').append(csv(mode.label())).append(',')
                            .append(r.total()).append(',')
                            .append(r.fallback() ? "是" : "否").append(',')
                            .append(csv(topTitle)).append(',')
                            .append(csv(topUrl)).append(',')
                            .append(topScore).append(',')
                            .append(r.tookMs()).append('\n');
                }
                System.out.println("-".repeat(96));
            }
        }
        Files.writeString(csv, sb.toString(), StandardCharsets.UTF_8);
        Log.info("对比实验结果已写入 %s", csv);
    }

    // ----------------------------------------------------------------- bench

    private static void bench(Map<String, String> opt) throws Exception {
        List<Path> pages = new ArrayList<>();
        if (Files.isDirectory(Env.PAGES)) {
            try (var s = Files.list(Env.PAGES)) {
                pages = s.filter(p -> p.getFileName().toString().endsWith(".html")).sorted().toList();
            }
        }
        if (pages.isEmpty()) {
            System.out.println("没有可用的页面，请先执行 crawl 或 demo。");
            return;
        }
        List<Integer> steps = new ArrayList<>();
        String stepsArg = opt.getOrDefault("steps", "");
        if (!stepsArg.isBlank()) {
            for (String s : stepsArg.split(",")) {
                steps.add(Integer.parseInt(s.trim()));
            }
        } else {
            int n = pages.size();
            for (int f : new int[]{25, 50, 75, 100}) {
                int v = Math.max(1, (int) Math.round(n * f / 100.0));
                if (!steps.contains(v)) {
                    steps.add(v);
                }
            }
        }

        Util.ensureDir(Env.OUT);
        Path csv = Env.OUT.resolve("bench-index.csv");
        StringBuilder sb = new StringBuilder("\uFEFF文档数,总耗时ms,单篇耗时ms,索引体积KB,单篇索引KB,平均正文长度\n");
        System.out.printf("%n%-8s %-10s %-10s %-12s %-12s %s%n",
                "文档数", "总耗时ms", "单篇ms", "索引KB", "单篇KB", "平均正文字数");
        System.out.println("-".repeat(76));

        Path work = Env.OUT.resolve("bench");
        // 预热一次，消除类加载与 JIT 的固定开销，否则第一档数据会被严重拉高
        Path warmPages = work.resolve("pages-warmup");
        deleteTree(warmPages);
        Util.ensureDir(warmPages);
        for (Path p : pages.subList(0, Math.min(3, pages.size()))) {
            Files.copy(p, warmPages.resolve(p.getFileName()), StandardCopyOption.REPLACE_EXISTING);
        }
        IndexBuilder.build(warmPages, work.resolve("index-warmup"), true, false);

        for (int step : steps) {
            Path subPages = work.resolve("pages-" + step);
            Path subIndex = work.resolve("index-" + step);
            deleteTree(subPages);
            deleteTree(subIndex);
            Util.ensureDir(subPages);

            List<Path> subset = pages.subList(0, Math.min(step, pages.size()));
            for (Path p : subset) {
                Files.copy(p, subPages.resolve(p.getFileName()), StandardCopyOption.REPLACE_EXISTING);
            }
            IndexBuilder.build(subPages, subIndex, true, false);
            deleteTree(subIndex);
            IndexBuilder.BuildReport r = IndexBuilder.build(subPages, subIndex, true, false);
            double perDoc = r.docs() == 0 ? 0 : (double) r.millis() / r.docs();
            double kbPerDoc = r.docs() == 0 ? 0 : r.indexBytes() / 1024.0 / r.docs();
            System.out.printf("%-8d %-10d %-10.2f %-12.1f %-12.2f %.0f%n",
                    r.docs(), r.millis(), perDoc, r.indexBytes() / 1024.0, kbPerDoc, r.avgTextChars());
            sb.append(r.docs()).append(',')
                    .append(r.millis()).append(',')
                    .append(String.format(Locale.ROOT, "%.2f", perDoc)).append(',')
                    .append(String.format(Locale.ROOT, "%.1f", r.indexBytes() / 1024.0)).append(',')
                    .append(String.format(Locale.ROOT, "%.2f", kbPerDoc)).append(',')
                    .append(String.format(Locale.ROOT, "%.0f", r.avgTextChars())).append('\n');
        }
        Files.writeString(csv, sb.toString(), StandardCharsets.UTF_8);
        Log.info("索引效率实验数据已写入 %s", csv);
    }

    // ----------------------------------------------------------------- stats

    private static void stats() throws Exception {
        try (SearchService search = new SearchService()) {
            SearchService.Stats s = search.stats();
            System.out.printf("%n索引状态: %s%n", s.ready() ? "就绪" : "未构建");
            System.out.printf("文档数      : %d%n", s.docs());
            System.out.printf("索引体积    : %s%n", Util.humanSize(s.indexBytes()));
            System.out.printf("分词器      : %s%n", s.analyzer());
            System.out.printf("相似度      : %s%n", s.similarity());
            System.out.printf("查询次数    : %d（平均 %.2f ms）%n", s.queryCount(), s.avgQueryMs());
            System.out.println();
        }
    }

    // ------------------------------------------------------------------ 工具

    private static void resetCorpus() throws Exception {
        if (Files.isDirectory(Env.PAGES)) {
            try (var s = Files.list(Env.PAGES)) {
                for (Path p : s.toList()) {
                    if (p.getFileName().toString().endsWith(".html")) {
                        Files.deleteIfExists(p);
                    }
                }
            }
        }
        Files.deleteIfExists(Env.META);
        try {
            deleteTree(Env.INDEX);
        } catch (java.nio.file.AccessDeniedException e) {
            // Windows 下旧实例仍持有索引文件句柄时，删除会失败；给出可操作的提示而非异常栈
            System.err.printf("旧索引文件正被占用（%s）%n"
                    + "通常是有另一个 InfoSeek 窗口还在运行：请先关闭它，或换个端口启动：%n"
                    + "  run.bat demo --port=8081%n", e.getFile());
            System.exit(2);
        }
    }

    private static void deleteTree(Path dir) throws Exception {
        if (!Files.exists(dir)) {
            return;
        }
        try (var s = Files.walk(dir)) {
            List<Path> all = s.sorted((a, b) -> b.getNameCount() - a.getNameCount()).toList();
            for (Path p : all) {
                Files.deleteIfExists(p);
            }
        }
    }

    private static String plain(String html) {
        if (html == null) {
            return "";
        }
        return html.replaceAll("</?em>", "").replace("&lt;", "<").replace("&gt;", ">")
                .replace("&quot;", "\"").replace("&#39;", "'").replace("&amp;", "&");
    }

    private static String csv(String s) {
        if (s == null) {
            return "";
        }
        String v = s.replace("\"", "\"\"");
        return v.contains(",") || v.contains("\n") || v.contains(" ") ? "\"" + v + "\"" : v;
    }

    private static int intOpt(Map<String, String> opt, String key, int def) {
        try {
            String v = opt.get(key);
            return v == null ? def : Integer.parseInt(v.trim());
        } catch (Exception e) {
            return def;
        }
    }

    private static Map<String, String> parseOptions(String[] args, int from) {
        Map<String, String> map = new LinkedHashMap<>();
        List<String> positional = new ArrayList<>();
        for (int i = from; i < args.length; i++) {
            String a = args[i];
            if (a.startsWith("--")) {
                String body = a.substring(2);
                int eq = body.indexOf('=');
                if (eq > 0) {
                    map.put(body.substring(0, eq), body.substring(eq + 1));
                } else {
                    map.put(body, "true");
                }
            } else {
                positional.add(a);
            }
        }
        map.put("_pos", String.join(" ", positional));
        return map;
    }

    private static void printHelp() {
        System.out.println("""

                InfoSeek — 基于 Lucene 的搜索引擎（信息检索实验二）
                ------------------------------------------------------------------
                用法: java -jar infoseek.jar <命令> [选项]

                  demo     一键演示：发布示例站点 → 抓取 → 建索引 → 启动界面
                           [--port=8080] [--seed-port=8765] [--max=80] [--depth=2] [--fresh=false]

                  crawl    抓取网页
                           --seeds=http://a/,http://b/  [--max=100] [--depth=2] [--delay=150] [--robots=false]

                  index    为已抓取页面建立索引（默认增量，--rebuild 清空重建）

                  serve    仅启动搜索界面 [--port=8080] [--host=127.0.0.1]

                  search   命令行检索 "查询词" [--mode=auto|phrase|boolean|substring|fuzzy] [--size=10] [--and]

                  eval     批量对比实验，输出 data/out/eval-*.csv
                           --queries="查询1|查询2"

                  bench    索引构建效率实验（随网页规模变化），输出 data/out/bench-index.csv
                           [--steps=10,20,40]

                  stats    查看当前索引统计
                """);
    }
}
