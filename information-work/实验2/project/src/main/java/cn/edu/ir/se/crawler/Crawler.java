package cn.edu.ir.se.crawler;

import cn.edu.ir.se.Env;
import cn.edu.ir.se.util.Json;
import cn.edu.ir.se.util.Log;
import cn.edu.ir.se.util.Util;
import org.jsoup.Jsoup;
import org.jsoup.nodes.Document;
import org.jsoup.nodes.Element;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.Duration;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * 网页搜集模块：广度优先（BFS）爬虫。
 *
 * <p>实现要点与实验要求对应：
 * <ul>
 *   <li>同站点约束（只抓取种子同 host 的页面），避免跑飞；</li>
 *   <li>最大抓取页数 / 最大深度限制，便于控制语料规模做对比实验；</li>
 *   <li>遵循 robots.txt（简易实现：User-agent 分组 + Disallow/Allow 前缀匹配）；</li>
 *   <li>抓取间隔（politeness delay），避免对目标站点造成压力；</li>
 *   <li>原始网页按 UTF-8 落盘，作为预处理与「网页快照」的唯一数据源。</li>
 * </ul>
 */
public final class Crawler {

    /** 抓取参数。 */
    public static final class Options {
        public List<String> seeds = new ArrayList<>();
        public int maxPages = 200;
        public int maxDepth = 2;
        public int delayMs = 120;
        public int timeoutSec = 15;
        public boolean respectRobots = true;
        public String userAgent =
                "InfoSeekBot/1.0 (Information Retrieval course project; contact: student@example.edu)";

        public Options seed(String... urls) {
            this.seeds.addAll(List.of(urls));
            return this;
        }
    }

    /** 抓取结果概要。 */
    public record Summary(int fetched, int failed, int skipped, long elapsedMs, int hosts) {
    }

    private static final Pattern CHARSET_IN_META =
            Pattern.compile("charset\\s*=\\s*[\"']?([a-zA-Z0-9_\\-]+)", Pattern.CASE_INSENSITIVE);

    private static final Set<String> BLOCKED_EXT = Set.of(
            "jpg", "jpeg", "png", "gif", "bmp", "webp", "svg", "ico",
            "css", "js", "json", "xml", "rss", "zip", "gz", "rar", "7z",
            "pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx",
            "mp3", "mp4", "avi", "mov", "wav", "flv",
            "exe", "apk", "dmg", "iso", "woff", "woff2", "ttf", "eot");

    private final Options opt;
    private final HttpClient http;
    private final Map<String, RobotsRules> robotsCache = new HashMap<>();
    private final Set<String> visited = new HashSet<>();
    private final Set<String> bodyHashes = new HashSet<>();
    private final Set<String> hosts = new LinkedHashSet<>();

    private int fetched;
    private int failed;
    private int skipped;
    private long startedAt;

    public Crawler(Options opt) {
        this.opt = opt;
        this.http = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(Math.min(10, opt.timeoutSec)))
                .followRedirects(HttpClient.Redirect.NORMAL)
                .build();
    }

    public Summary run() {
        if (opt.seeds.isEmpty()) {
            throw new IllegalArgumentException("至少需要一个种子 URL");
        }
        Util.ensureDir(Env.PAGES);
        Util.ensureDir(Env.DATA);
        startedAt = System.currentTimeMillis();

        Deque<String> queue = new ArrayDeque<>();
        Map<String, Integer> depthOf = new HashMap<>();
        for (String s : opt.seeds) {
            String url = normalize(s);
            if (url != null && visited.add(url)) {
                queue.add(url);
                depthOf.put(url, 0);
            }
        }
        for (String s : opt.seeds) {
            try {
                hosts.add(URI.create(s).getHost());
            } catch (Exception ignored) {
            }
        }

        Log.info("开始抓取，种子 %d 个，上限 %d 页 / 深度 %d / 间隔 %dms / robots=%s",
                queue.size(), opt.maxPages, opt.maxDepth, opt.delayMs, opt.respectRobots);

        while (!queue.isEmpty() && fetched < opt.maxPages) {
            String url = queue.poll();
            int depth = depthOf.getOrDefault(url, 0);
            if (!sameHost(url)) {
                skipped++;
                continue;
            }
            if (opt.respectRobots && !robotsAllows(url)) {
                Log.warn("robots.txt 禁止抓取: %s", url);
                skipped++;
                continue;
            }

            Document doc = fetch(url, depth);
            if (doc == null) {
                continue;
            }
            fetched++;

            if (fetched % 10 == 0 || fetched <= 3) {
                Log.info("已抓取 %d 页 | %s", fetched, shorten(url));
            }

            if (depth < opt.maxDepth) {
                for (String link : extractLinks(doc, url)) {
                    if (fetched + queue.size() >= opt.maxPages * 3L) {
                        break;
                    }
                    if (visited.add(link)) {
                        depthOf.put(link, depth + 1);
                        queue.add(link);
                    }
                }
            }
            sleep(opt.delayMs);
        }

        long elapsed = System.currentTimeMillis() - startedAt;
        Log.info("抓取结束：成功 %d 页，失败 %d，跳过 %d，用时 %.1fs，原始页面目录 %s",
                fetched, failed, skipped, elapsed / 1000.0, Env.PAGES);
        return new Summary(fetched, failed, skipped, elapsed, hosts.size());
    }

    /** 抓取单页：保存原始 HTML + 追加元数据，返回已解析的 Document（供抽取链接）。 */
    private Document fetch(String url, int depth) {
        try {
            HttpRequest req = HttpRequest.newBuilder(URI.create(url))
                    .timeout(Duration.ofSeconds(opt.timeoutSec))
                    .header("User-Agent", opt.userAgent)
                    .header("Accept", "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8")
                    .header("Accept-Language", "zh-CN,zh;q=0.9,en;q=0.8")
                    .GET()
                    .build();

            HttpResponse<byte[]> resp = http.send(req, HttpResponse.BodyHandlers.ofByteArray());
            int status = resp.statusCode();
            if (status < 200 || status >= 300) {
                failed++;
                return null;
            }
            String contentType = resp.headers().firstValue("content-type").orElse("text/html");
            if (!contentType.toLowerCase(Locale.ROOT).contains("html")) {
                skipped++;
                return null;
            }
            byte[] body = resp.body();
            if (body == null || body.length == 0 || body.length > 4 * 1024 * 1024) {
                skipped++;
                return null;
            }

            Charset cs = detectCharset(resp, body);
            String html = new String(body, cs);
            String finalUrl = normalize(resp.uri().toString());
            if (finalUrl == null) {
                failed++;
                return null;
            }

            // 内容级去重：/ 与 /index.html 之类不同 URL 指向同一页面时只保留一份
            if (!bodyHashes.add(Util.sha1Hex(html))) {
                skipped++;
                return null;
            }

            Document doc = Jsoup.parse(html, finalUrl);

            String id = Util.sha1Hex(finalUrl).substring(0, 16);
            Path file = Env.PAGES.resolve(id + ".html");
            Files.writeString(file, html, StandardCharsets.UTF_8,
                    StandardOpenOption.CREATE, StandardOpenOption.TRUNCATE_EXISTING);

            String meta = String.format(Locale.ROOT,
                    "{\"id\":%s,\"url\":%s,\"title\":%s,\"host\":%s,\"status\":%d,"
                            + "\"fetchTime\":%d,\"depth\":%d,\"bytes\":%d}%n",
                    Json.str(id), Json.str(finalUrl), Json.str(doc.title()),
                    Json.str(URI.create(finalUrl).getHost()), status,
                    System.currentTimeMillis(), depth, body.length);
            Files.writeString(Env.META, meta, StandardCharsets.UTF_8,
                    StandardOpenOption.CREATE, StandardOpenOption.APPEND);
            return doc;
        } catch (Exception e) {
            failed++;
            Log.warn("抓取失败 %s -> %s", shorten(url), e.getClass().getSimpleName() + ": " + e.getMessage());
            return null;
        }
    }

    /** 从 Content-Type 或 meta 标签推断字符集，兜底 UTF-8（国内站点大量 GBK 页面）。 */
    private Charset detectCharset(HttpResponse<?> resp, byte[] body) {
        String headerCs = resp.headers().firstValue("content-type").orElse("");
        Matcher m = CHARSET_IN_META.matcher(headerCs);
        if (m.find()) {
            Charset cs = safeCharset(m.group(1));
            if (cs != null) {
                return cs;
            }
        }
        String head = new String(body, 0, Math.min(body.length, 4096), StandardCharsets.ISO_8859_1);
        m = CHARSET_IN_META.matcher(head);
        if (m.find()) {
            Charset cs = safeCharset(m.group(1));
            if (cs != null) {
                return cs;
            }
        }
        return StandardCharsets.UTF_8;
    }

    private Charset safeCharset(String name) {
        try {
            return Charset.isSupported(name) ? Charset.forName(name) : null;
        } catch (Exception e) {
            return null;
        }
    }

    private List<String> extractLinks(Document doc, String baseUrl) {
        Set<String> links = new LinkedHashSet<>();
        for (Element a : doc.select("a[href]")) {
            String abs = a.absUrl("href");
            String norm = normalize(abs);
            if (norm == null) {
                continue;
            }
            if (blockedExtension(norm) || !sameHost(norm)) {
                continue;
            }
            links.add(norm);
        }
        return new ArrayList<>(links);
    }

    private boolean blockedExtension(String url) {
        URI uri;
        try {
            uri = URI.create(url);
        } catch (IllegalArgumentException e) {
            // 非法链接（未编码的中文、裸 # 等）直接视为不可抓取，不能让一页坏链中断整轮抓取
            return true;
        }
        String path = uri.getPath();
        if (path == null) {
            return true;
        }
        int dot = path.lastIndexOf('.');
        if (dot < 0 || dot < path.lastIndexOf('/')) {
            return false;
        }
        return BLOCKED_EXT.contains(path.substring(dot + 1).toLowerCase(Locale.ROOT));
    }

    private boolean sameHost(String url) {
        try {
            String host = URI.create(url).getHost();
            return host != null && hosts.contains(host);
        } catch (Exception e) {
            return false;
        }
    }

    /** URL 规范化：去片段、补根路径、去掉空查询串，保证同一页面不被重复抓取。 */
    static String normalize(String url) {
        if (url == null || url.isBlank()) {
            return null;
        }
        String u = url.trim();
        if (!u.startsWith("http://") && !u.startsWith("https://")) {
            return null;
        }
        try {
            URI uri = URI.create(u);
            // 必须用 raw 版本：getPath()/getQuery() 返回解码后的字符串，
            // 若原 URL 的 path/query 里含 %23、%E5 等编码，重建后会得到非法 URI
            String path = uri.getRawPath();
            if (path == null || path.isEmpty()) {
                path = "/";
            }
            String query = uri.getRawQuery();
            StringBuilder sb = new StringBuilder();
            sb.append(uri.getScheme().toLowerCase(Locale.ROOT)).append("://")
                    .append(uri.getHost().toLowerCase(Locale.ROOT));
            int port = uri.getPort();
            if (port > 0 && port != 80 && port != 443) {
                sb.append(':').append(port);
            }
            sb.append(path);
            if (query != null && !query.isBlank()) {
                sb.append('?').append(query);
            }
            return sb.toString();
        } catch (Exception e) {
            return null;
        }
    }

    // ------------------------------------------------------------------ robots

    private boolean robotsAllows(String url) {
        try {
            URI uri = URI.create(url);
            String host = uri.getHost();
            RobotsRules rules = robotsCache.get(host);
            if (rules == null) {
                rules = loadRobots(uri.getScheme() + "://" + host + ":" + portOf(uri) + "/robots.txt",
                        host + ":" + portOf(uri));
                robotsCache.put(host, rules);
            }
            return rules.allows(uri.getPath() == null || uri.getPath().isEmpty() ? "/" : uri.getPath());
        } catch (Exception e) {
            return true;
        }
    }

    private int portOf(URI uri) {
        if (uri.getPort() > 0) {
            return uri.getPort();
        }
        return "https".equalsIgnoreCase(uri.getScheme()) ? 443 : 80;
    }

    private RobotsRules loadRobots(String robotsUrl, String key) {
        try {
            HttpRequest req = HttpRequest.newBuilder(URI.create(robotsUrl))
                    .timeout(Duration.ofSeconds(8))
                    .header("User-Agent", opt.userAgent)
                    .GET()
                    .build();
            HttpResponse<String> resp = http.send(req, HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
            if (resp.statusCode() != 200) {
                return RobotsRules.ALLOW_ALL;
            }
            RobotsRules rules = RobotsRules.parse(resp.body(), "infoseekbot");
            Log.info("已加载 robots.txt [%s]：Disallow %d 条", key, rules.disallowCount());
            return rules;
        } catch (Exception e) {
            return RobotsRules.ALLOW_ALL;
        }
    }

    private void sleep(int ms) {
        if (ms <= 0) {
            return;
        }
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    private static String shorten(String url) {
        return url.length() <= 90 ? url : url.substring(0, 87) + "...";
    }
}
