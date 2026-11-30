package cn.edu.ir.se.preprocess;

import org.jsoup.Jsoup;
import org.jsoup.nodes.Document;
import org.jsoup.nodes.Element;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/**
 * 网页预处理：从原始 HTML 中剥离模板噪声，抽取标题、描述与正文。
 *
 * <p>处理流程：
 * <ol>
 *   <li>解析 HTML（Jsoup 容错解析，自动补齐标签）；</li>
 *   <li>移除 script/style/noscript/iframe/form 等非正文节点；</li>
 *   <li>移除 nav/header/footer/aside 以及常见 CSS 类名的导航、广告、评论、面包屑区块；</li>
 *   <li>在 article/main/#content/.post 等候选容器中选择正文最长的作为正文区；</li>
 *   <li>按块级元素抽取段落并归一化空白，同时统计「噪声占比」用于评估预处理效果。</li>
 * </ol>
 */
public final class HtmlProcessor {

    /** 预处理结果。 */
    public record ParsedPage(
            String title,
            String description,
            String keywords,
            String text,
            double noiseRatio,
            int rawChars,
            int textChars,
            int linkCount,
            int imageCount) {
    }

    private static final String NOISE_SELECTOR = String.join(",",
            "script", "style", "noscript", "iframe", "svg", "canvas", "form", "button", "input", "select",
            "nav", "header", "footer", "aside",
            ".nav", ".navbar", ".navigation", ".menu", ".topbar",
            ".footer", ".site-footer", ".copyright",
            ".sidebar", ".side", ".aside", ".widget", ".friend-links", ".links",
            ".ad", ".ads", ".advert", ".advertisement", ".banner",
            ".comment", ".comments", "#comments", ".share", ".social",
            ".breadcrumb", ".crumbs", ".pagination", ".pager", ".toolbar");

    private static final String MAIN_CANDIDATE_SELECTOR = String.join(",",
            "article", "main", "[role=main]", "#content", "#main", "#article",
            ".content", ".main", ".post", ".article", ".entry", ".markdown-body", ".blog-content");

    private static final String BLOCK_SELECTOR = "h1,h2,h3,h4,h5,p,li,blockquote,pre,td,dd,figcaption";

    private HtmlProcessor() {
    }

    public static ParsedPage process(String html, String baseUrl) {
        Document doc = Jsoup.parse(html == null ? "" : html, baseUrl);

        String rawText = normalize(doc.body() != null ? doc.body().text() : doc.text());
        int rawChars = rawText.length();

        String title = cleanTitle(doc);
        String description = meta(doc, "description");
        String keywords = meta(doc, "keywords");

        Document cleaned = doc.clone();
        cleaned.select(NOISE_SELECTOR).remove();
        cleaned.select("script,style,noscript,iframe,svg,canvas").remove();

        int linkCount = doc.select("a[href]").size();
        int imageCount = doc.select("img").size();

        Element container = pickContainer(cleaned);
        String text = extractText(container);

        if (text.isBlank()) {
            text = normalize(cleaned.text());
        }
        if (description.isBlank()) {
            description = firstChars(text, 150);
        }

        double noise = rawChars == 0 ? 0.0 : 1.0 - Math.min(1.0, (double) text.length() / rawChars);
        noise = Math.max(0.0, Math.min(1.0, noise));

        return new ParsedPage(title, description, keywords, text,
                noise, rawChars, text.length(), linkCount, imageCount);
    }

    /** 选择正文容器：候选中正文文本最长者；若最长候选仍过短，则退回整个 body。 */
    private static Element pickContainer(Document doc) {
        Element body = doc.body();
        Element best = body;
        int bestLen = 0;
        for (Element el : doc.select(MAIN_CANDIDATE_SELECTOR)) {
            int len = el.text().length();
            if (len > bestLen) {
                best = el;
                bestLen = len;
            }
        }
        if (body != null && bestLen < Math.max(200, body.text().length() * 0.35)) {
            return body;
        }
        return best == null ? doc : best;
    }

    /** 按块级元素抽取段落，保留段落边界，便于生成摘要时按句切分。 */
    private static String extractText(Element container) {
        Set<String> lines = new LinkedHashSet<>();
        for (Element el : container.select(BLOCK_SELECTOR)) {
            if (el.select("a").size() > 3 && el.text().length() < 80) {
                continue; // 链接密集的短块多为导航/列表页脚，视为噪声
            }
            String t = normalize(el.text());
            if (t.length() >= 6) {
                lines.add(t);
            }
        }
        if (lines.size() < 3) {
            return normalize(container.text());
        }
        List<String> out = new ArrayList<>(lines);
        return String.join("\n", out);
    }

    private static String cleanTitle(Document doc) {
        String title = doc.title() == null ? "" : doc.title().trim();
        if (title.isEmpty()) {
            Element h1 = doc.selectFirst("h1");
            if (h1 != null) {
                title = h1.text().trim();
            }
        }
        return normalize(title);
    }

    private static String meta(Document doc, String name) {
        Element el = doc.selectFirst("meta[name=" + name + "]");
        if (el == null) {
            el = doc.selectFirst("meta[property=og:" + name + "]");
        }
        return el == null ? "" : normalize(el.attr("content"));
    }

    static String normalize(String s) {
        if (s == null) {
            return "";
        }
        return s.replace('\u00a0', ' ')
                .replace('\u3000', ' ')
                .replaceAll("[\\t\\x0B\\f\\r]", " ")
                .replaceAll(" {2,}", " ")
                .replaceAll("\\n{2,}", "\n")
                .trim();
    }

    private static String firstChars(String s, int n) {
        if (s == null) {
            return "";
        }
        String flat = s.replace('\n', ' ').trim();
        return flat.length() <= n ? flat : flat.substring(0, n) + "…";
    }
}
