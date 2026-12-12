package cn.edu.ir.se.web;

import cn.edu.ir.se.Env;
import cn.edu.ir.se.index.IndexBuilder;
import cn.edu.ir.se.index.MetaStore;
import cn.edu.ir.se.search.Hit;
import cn.edu.ir.se.search.QueryMode;
import cn.edu.ir.se.search.Result;
import cn.edu.ir.se.search.SearchService;
import cn.edu.ir.se.util.Json;
import cn.edu.ir.se.util.Log;
import cn.edu.ir.se.util.Util;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import org.jsoup.Jsoup;
import org.jsoup.nodes.Document;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.Executors;
import java.util.concurrent.locks.ReentrantLock;
import java.util.regex.Pattern;

/**
 * 内置 Web 服务：提供搜索界面（静态资源）、检索 API、索引统计与网页快照。
 * 依赖 JDK 自带的 com.sun.net.httpserver，无需额外容器。
 */
public final class WebServer {

    private static final Pattern ID_PATTERN = Pattern.compile("^[0-9a-f]{8,32}$");

    private final SearchService search;
    private final ReentrantLock reindexLock = new ReentrantLock();
    private Map<String, MetaStore.Meta> metaCache = Map.of();

    private WebServer(SearchService search) {
        this.search = search;
        this.metaCache = MetaStore.load();
    }

    public static void start(String host, int port, SearchService search) throws IOException {
        WebServer app = new WebServer(search);
        search.warmup();
        HttpServer server = HttpServer.create(new InetSocketAddress(host, port), 0);
        server.setExecutor(Executors.newFixedThreadPool(8));

        server.createContext("/api/search", app::handleSearch);
        server.createContext("/api/stats", app::handleStats);
        server.createContext("/api/examples", app::handleExamples);
        server.createContext("/api/reindex", app::handleReindex);
        server.createContext("/snapshot", app::handleSnapshot);
        server.createContext("/", app::handleStatic);

        server.start();
        System.out.println();
        Log.info("搜索引擎已启动：http://%s:%d", "0.0.0.0".equals(host) ? "127.0.0.1" : host, port);
        System.out.println();
    }

    // ------------------------------------------------------------------ API

    private void handleSearch(HttpExchange ex) throws IOException {
        try {
            Map<String, String> p = query(ex);
            String q = p.getOrDefault("q", "");
            QueryMode mode = QueryMode.of(p.get("mode"));
            int page = parseInt(p.get("page"), 1);
            int size = parseInt(p.get("size"), 10);
            boolean and = "1".equals(p.get("and")) || "true".equals(p.get("and"));

            Result r = search.search(q, mode, page, size, and);
            String json = resultJson(r);
            send(ex, 200, "application/json; charset=utf-8", json);
        } catch (Exception e) {
            Log.error("检索接口异常: %s", e.toString());
            send(ex, 500, "application/json; charset=utf-8",
                    "{\"error\":" + Json.str(e.toString()) + "}");
        }
    }

    private void handleStats(HttpExchange ex) throws IOException {
        try {
            SearchService.Stats s = search.stats();
            int pages = 0;
            if (Files.isDirectory(Env.PAGES)) {
                try (var stream = Files.list(Env.PAGES)) {
                    pages = (int) stream.filter(f -> f.getFileName().toString().endsWith(".html")).count();
                }
            }
            String build = IndexBuilder.lastBuildJson();
            StringBuilder sb = new StringBuilder("{");
            sb.append("\"docs\":").append(s.docs());
            sb.append(",\"indexBytes\":").append(s.indexBytes());
            sb.append(",\"indexHuman\":").append(Json.str(Util.humanSize(s.indexBytes())));
            sb.append(",\"pages\":").append(pages);
            sb.append(",\"queryCount\":").append(s.queryCount());
            sb.append(",\"avgQueryMs\":").append(String.format(Locale.ROOT, "%.2f", s.avgQueryMs()));
            sb.append(",\"analyzer\":").append(Json.str(s.analyzer()));
            sb.append(",\"similarity\":").append(Json.str(s.similarity()));
            sb.append(",\"ready\":").append(s.ready());
            sb.append(",\"build\":").append(build == null ? "null" : build);
            sb.append("}");
            send(ex, 200, "application/json; charset=utf-8", sb.toString());
        } catch (Exception e) {
            send(ex, 500, "application/json; charset=utf-8",
                    "{\"error\":" + Json.str(e.toString()) + "}");
        }
    }

    /** 首页「试试」用的示例词，从当前索引取，避免写死后换语料全部零命中。 */
    private void handleExamples(HttpExchange ex) throws IOException {
        try {
            List<String> words = search.examples(8);
            StringBuilder sb = new StringBuilder("{\"words\":[");
            for (int i = 0; i < words.size(); i++) {
                if (i > 0) {
                    sb.append(',');
                }
                sb.append(Json.str(words.get(i)));
            }
            sb.append("]}");
            send(ex, 200, "application/json; charset=utf-8", sb.toString());
        } catch (Exception e) {
            Log.error("示例词接口异常: %s", e.toString());
            send(ex, 500, "application/json; charset=utf-8",
                    "{\"error\":" + Json.str(e.toString()) + "}");
        }
    }

    private void handleReindex(HttpExchange ex) throws IOException {
        if (!"POST".equalsIgnoreCase(ex.getRequestMethod())) {
            send(ex, 405, "application/json; charset=utf-8", "{\"error\":\"仅支持 POST\"}");
            return;
        }
        if (!reindexLock.tryLock()) {
            send(ex, 409, "application/json; charset=utf-8", "{\"error\":\"正在重建索引，请稍候\"}");
            return;
        }
        try {
            IndexBuilder.BuildReport report = IndexBuilder.build(false);
            search.refresh();
            metaCache = MetaStore.load();
            String json = "{\"ok\":true,\"docs\":" + report.docs()
                    + ",\"millis\":" + report.millis()
                    + ",\"indexBytes\":" + report.indexBytes()
                    + ",\"avgTextChars\":" + String.format(Locale.ROOT, "%.0f", report.avgTextChars())
                    + ",\"avgNoise\":" + String.format(Locale.ROOT, "%.4f", report.avgNoise())
                    + "}";
            send(ex, 200, "application/json; charset=utf-8", json);
        } catch (Exception e) {
            Log.error("重建索引失败: %s", e.toString());
            send(ex, 500, "application/json; charset=utf-8",
                    "{\"ok\":false,\"error\":" + Json.str(e.toString()) + "}");
        } finally {
            reindexLock.unlock();
        }
    }

    // -------------------------------------------------------------- 网页快照

    private void handleSnapshot(HttpExchange ex) throws IOException {
        Map<String, String> p = query(ex);
        String id = p.getOrDefault("id", "");
        if (!ID_PATTERN.matcher(id).matches()) {
            send(ex, 400, "text/plain; charset=utf-8", "非法快照编号");
            return;
        }
        Path file = Env.PAGES.resolve(id + ".html");
        if (!Files.exists(file)) {
            send(ex, 404, "text/html; charset=utf-8", "<h3>快照不存在</h3>");
            return;
        }
        String html = Files.readString(file, StandardCharsets.UTF_8);
        MetaStore.Meta meta = metaCache.get(id);
        String url = meta != null ? meta.url() : "";

        Document doc = Jsoup.parse(html, url);
        doc.select("script,iframe,object,embed,noscript").remove();

        String banner = "<div style=\"position:sticky;top:0;z-index:2147483647;"
                + "font:13px/1.6 -apple-system,BlinkMacSystemFont,'Segoe UI','Microsoft YaHei',sans-serif;"
                + "background:#0f172a;color:#e2e8f0;padding:9px 16px;display:flex;gap:16px;"
                + "align-items:center;flex-wrap:wrap;box-shadow:0 2px 10px rgba(0,0,0,.25)\">"
                + "<span style=\"background:#2563eb;color:#fff;border-radius:4px;padding:2px 8px;font-weight:600\">网页快照</span>"
                + "<span style=\"opacity:.75\">抓取时间：" + (meta != null && meta.fetchTime() > 0
                ? new java.text.SimpleDateFormat("yyyy-MM-dd HH:mm:ss").format(new java.util.Date(meta.fetchTime()))
                : "未知") + "</span>"
                + "<a href=\"" + url + "\" target=\"_blank\" rel=\"noreferrer\" "
                + "style=\"color:#93c5fd;text-decoration:none\">原网页链接</a>"
                + "<a href=\"javascript:history.length>1?history.back():location.href='/'\" "
                + "style=\"color:#93c5fd;text-decoration:none\">返回搜索结果</a>"
                + "</div>";

        if (!url.isEmpty()) {
            doc.head().prependElement("base").attr("href", url);
        }
        doc.body().prepend(banner);
        send(ex, 200, "text/html; charset=utf-8", doc.outerHtml());
    }

    // ---------------------------------------------------------------- 静态资源

    private void handleStatic(HttpExchange ex) throws IOException {
        String path = ex.getRequestURI().getPath();
        if ("/".equals(path) || "/index.html".equals(path)) {
            path = "/web/index.html";
        } else if ("/app.js".equals(path)) {
            path = "/web/app.js";
        } else if ("/style.css".equals(path)) {
            path = "/web/style.css";
        } else if ("/favicon.ico".equals(path)) {
            ex.sendResponseHeaders(204, -1);
            ex.close();
            return;
        } else {
            send(ex, 404, "text/plain; charset=utf-8", "Not Found");
            return;
        }
        try (InputStream in = WebServer.class.getResourceAsStream(path)) {
            if (in == null) {
                send(ex, 404, "text/plain; charset=utf-8", "Not Found: " + path);
                return;
            }
            byte[] bytes = in.readAllBytes();
            String type = path.endsWith(".html") ? "text/html; charset=utf-8"
                    : path.endsWith(".js") ? "application/javascript; charset=utf-8"
                    : "text/css; charset=utf-8";
            send(ex, 200, type, bytes);
        }
    }

    // ------------------------------------------------------------------ 工具

    private String resultJson(Result r) {
        StringBuilder sb = new StringBuilder(1024);
        sb.append("{\"query\":").append(Json.str(r.query()));
        sb.append(",\"mode\":").append(Json.str(r.mode().code()));
        sb.append(",\"modeLabel\":").append(Json.str(r.mode().label()));
        sb.append(",\"page\":").append(r.page());
        sb.append(",\"size\":").append(r.size());
        sb.append(",\"total\":").append(r.total());
        sb.append(",\"totalPages\":").append(r.totalPages());
        sb.append(",\"tookMs\":").append(r.tookMs());
        sb.append(",\"luceneQuery\":").append(Json.str(r.luceneQuery()));
        sb.append(",\"fallback\":").append(r.fallback());
        sb.append(",\"error\":").append(r.error() == null ? "null" : Json.str(r.error()));
        sb.append(",\"hits\":[");
        boolean first = true;
        for (Hit h : r.hits()) {
            if (!first) {
                sb.append(',');
            }
            first = false;
            sb.append("{\"id\":").append(Json.str(h.id()));
            sb.append(",\"url\":").append(Json.str(h.url()));
            sb.append(",\"host\":").append(Json.str(h.host()));
            sb.append(",\"title\":").append(Json.str(h.title()));
            sb.append(",\"snippet\":").append(Json.str(h.snippet()));
            sb.append(",\"score\":").append(String.format(Locale.ROOT, "%.4f", h.score()));
            sb.append(",\"fetchTime\":").append(h.fetchTime());
            sb.append(",\"depth\":").append(h.depth());
            sb.append(",\"noise\":").append(String.format(Locale.ROOT, "%.3f", h.noise()));
            sb.append(",\"chars\":").append(h.chars());
            sb.append(",\"snapshot\":").append(Json.str(h.snapshotUrl()));
            sb.append('}');
        }
        sb.append("]}");
        return sb.toString();
    }

    private static Map<String, String> query(HttpExchange ex) {
        Map<String, String> map = new HashMap<>();
        String raw = ex.getRequestURI().getRawQuery();
        if (raw == null || raw.isEmpty()) {
            return map;
        }
        for (String pair : raw.split("&")) {
            int eq = pair.indexOf('=');
            if (eq < 0) {
                map.put(decode(pair), "");
            } else {
                map.put(decode(pair.substring(0, eq)), decode(pair.substring(eq + 1)));
            }
        }
        return map;
    }

    private static String decode(String s) {
        try {
            return java.net.URLDecoder.decode(s, StandardCharsets.UTF_8);
        } catch (Exception e) {
            return s;
        }
    }

    private static int parseInt(String s, int def) {
        try {
            return s == null ? def : Integer.parseInt(s.trim());
        } catch (NumberFormatException e) {
            return def;
        }
    }

    private static void send(HttpExchange ex, int status, String contentType, String body) throws IOException {
        send(ex, status, contentType, body.getBytes(StandardCharsets.UTF_8));
    }

    private static void send(HttpExchange ex, int status, String contentType, byte[] body) throws IOException {
        ex.getResponseHeaders().set("Content-Type", contentType);
        ex.getResponseHeaders().set("Cache-Control", "no-store");
        ex.sendResponseHeaders(status, body.length);
        try (OutputStream os = ex.getResponseBody()) {
            os.write(body);
        }
    }
}
