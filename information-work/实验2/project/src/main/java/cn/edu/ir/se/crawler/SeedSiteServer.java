package cn.edu.ir.se.crawler;

import cn.edu.ir.se.Env;
import cn.edu.ir.se.util.Log;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;

import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Locale;
import java.util.concurrent.Executors;

/**
 * 演示用的本地示例站点：把 data/seed 作为静态站点发布出来，
 * 让爬虫走完整的 HTTP 抓取流程（而不是直接读本地文件），保证实验链路真实。
 */
public final class SeedSiteServer {

    private SeedSiteServer() {
    }

    public static void start(int port) throws IOException {
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", port), 0);
        server.setExecutor(Executors.newFixedThreadPool(4));
        server.createContext("/", SeedSiteServer::handle);
        server.start();
        Log.info("示例站点已发布：http://127.0.0.1:%d/ （根目录 %s）", port, Env.SEED);
    }

    private static void handle(HttpExchange ex) throws IOException {
        String path = ex.getRequestURI().getPath();
        if (path == null || "/".equals(path) || path.isEmpty()) {
            path = "/index.html";
        }
        Path file = Env.SEED.resolve(path.substring(1)).normalize();
        if (!file.startsWith(Env.SEED) || !Files.isRegularFile(file)) {
            byte[] body = "404 Not Found".getBytes(StandardCharsets.UTF_8);
            ex.sendResponseHeaders(404, body.length);
            try (OutputStream os = ex.getResponseBody()) {
                os.write(body);
            }
            return;
        }
        byte[] bytes = Files.readAllBytes(file);
        ex.getResponseHeaders().set("Content-Type", contentType(file.getFileName().toString()));
        ex.sendResponseHeaders(200, bytes.length);
        try (OutputStream os = ex.getResponseBody()) {
            os.write(bytes);
        }
    }

    private static String contentType(String name) {
        String n = name.toLowerCase(Locale.ROOT);
        if (n.endsWith(".html") || n.endsWith(".htm")) {
            return "text/html; charset=utf-8";
        }
        if (n.endsWith(".css")) {
            return "text/css; charset=utf-8";
        }
        if (n.endsWith(".js")) {
            return "application/javascript; charset=utf-8";
        }
        if (n.endsWith(".png")) {
            return "image/png";
        }
        return "application/octet-stream";
    }
}
