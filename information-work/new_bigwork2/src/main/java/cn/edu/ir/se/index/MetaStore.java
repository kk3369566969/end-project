package cn.edu.ir.se.index;

import cn.edu.ir.se.Env;
import cn.edu.ir.se.util.Log;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * 抓取元数据存储（data/meta.jsonl，每行一条 JSON）。
 * 只解析本项目自己写出的字段，因此采用轻量正则解析，避免引入 JSON 库。
 */
public final class MetaStore {

    /** 单条抓取元数据。 */
    public record Meta(String id, String url, String title, String host,
                       long fetchTime, int depth, long bytes) {
    }

    private static final Pattern FIELD =
            Pattern.compile("\"(id|url|title|host|status|fetchTime|depth|bytes)\"\\s*:\\s*(\"((?:[^\"\\\\]|\\\\.)*)\"|-?\\d+)");

    private MetaStore() {
    }

    public static Map<String, Meta> load() {
        Map<String, Meta> map = new LinkedHashMap<>();
        Path metaFile = Env.META;
        if (!Files.exists(metaFile)) {
            return map;
        }
        try {
            List<String> lines = Files.readAllLines(metaFile, StandardCharsets.UTF_8);
            for (String line : lines) {
                String t = line.trim();
                if (t.isEmpty() || !t.startsWith("{")) {
                    continue;
                }
                Map<String, String> kv = parseLine(t);
                String id = kv.get("id");
                String url = kv.get("url");
                if (id == null || url == null) {
                    continue;
                }
                map.put(id, new Meta(
                        id,
                        url,
                        kv.getOrDefault("title", ""),
                        kv.getOrDefault("host", ""),
                        parseLong(kv.get("fetchTime")),
                        (int) parseLong(kv.get("depth")),
                        parseLong(kv.get("bytes"))));
            }
        } catch (IOException e) {
            Log.warn("读取 meta.jsonl 失败: %s", e.getMessage());
        }
        return map;
    }

    private static Map<String, String> parseLine(String line) {
        Map<String, String> kv = new LinkedHashMap<>();
        Matcher m = FIELD.matcher(line);
        while (m.find()) {
            String key = m.group(1);
            String quoted = m.group(3);
            kv.put(key, quoted != null ? unescape(quoted) : m.group(2));
        }
        return kv;
    }

    private static String unescape(String s) {
        StringBuilder sb = new StringBuilder(s.length());
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == '\\' && i + 1 < s.length()) {
                char n = s.charAt(++i);
                switch (n) {
                    case 'n' -> sb.append('\n');
                    case 'r' -> sb.append('\r');
                    case 't' -> sb.append('\t');
                    case '"' -> sb.append('"');
                    case '\\' -> sb.append('\\');
                    case 'u' -> {
                        if (i + 4 < s.length()) {
                            try {
                                sb.append((char) Integer.parseInt(s.substring(i + 1, i + 5), 16));
                                i += 4;
                            } catch (NumberFormatException e) {
                                sb.append(n);
                            }
                        }
                    }
                    default -> sb.append(n);
                }
            } else {
                sb.append(c);
            }
        }
        return sb.toString();
    }

    private static long parseLong(String s) {
        if (s == null) {
            return 0L;
        }
        try {
            return Long.parseLong(s);
        } catch (NumberFormatException e) {
            return 0L;
        }
    }
}
