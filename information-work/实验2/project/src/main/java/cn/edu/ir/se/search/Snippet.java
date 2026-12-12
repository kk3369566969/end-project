package cn.edu.ir.se.search;

import org.apache.lucene.analysis.Analyzer;
import org.apache.lucene.analysis.TokenStream;
import org.apache.lucene.analysis.tokenattributes.CharTermAttribute;
import org.apache.lucene.analysis.tokenattributes.OffsetAttribute;

import java.io.IOException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;

/**
 * 摘要与高亮工具。
 *
 * <p>Lucene 自带的 Highlighter 依赖词项位置匹配，在中文字符级子串/模糊查询下容易失效，
 * 这里实现「命中密度最大窗口 + 词边界对齐高亮」：
 * <ol>
 *   <li>围绕每个命中位置取长度约 maxLen 的候选窗口，选命中密度最高的作为摘要；</li>
 *   <li>用与索引一致的分词器对摘要重新切词，只有落在词边界上的命中才高亮，
 *       避免「搜索引擎」里的「索引」被误标；</li>
 *   <li>若分词高亮无命中（例如单字查询），退化为子串匹配高亮。</li>
 * </ol>
 */
public final class Snippet {

    private record Tok(String term, int start, int end) {
    }

    private Snippet() {
    }

    public static String snippet(String text, List<String> terms, int maxLen, Analyzer analyzer) {
        if (text == null || text.isBlank()) {
            return "";
        }
        String flat = text.replace('\n', ' ').replaceAll("\\s{2,}", " ").trim();
        if (flat.length() <= maxLen) {
            return highlight(flat, terms, analyzer);
        }
        List<String> lowered = lowerTerms(terms);
        String lower = flat.toLowerCase(Locale.ROOT);

        int bestStart = 0;
        int bestScore = -1;
        if (!lowered.isEmpty()) {
            for (int p : occurrences(lower, lowered)) {
                int start = Math.max(0, p - maxLen / 3);
                start = Math.min(start, Math.max(0, flat.length() - maxLen));
                int score = countIn(lower, lowered, start, start + maxLen);
                if (score > bestScore) {
                    bestScore = score;
                    bestStart = start;
                }
            }
        }
        int aligned = alignStart(flat, bestStart);
        if (aligned < bestStart + 20) {
            bestStart = aligned;
        }
        int end = Math.min(flat.length(), bestStart + maxLen);
        String win = flat.substring(bestStart, end);
        StringBuilder sb = new StringBuilder();
        if (bestStart > 0) {
            sb.append("…");
        }
        sb.append(highlight(win, terms, analyzer));
        if (end < flat.length()) {
            sb.append("…");
        }
        return sb.toString();
    }

    /** 高亮但不截断，用于标题。 */
    public static String highlight(String text, List<String> terms, Analyzer analyzer) {
        if (text == null || text.isEmpty()) {
            return "";
        }
        List<int[]> ranges = tokenRanges(text, terms, analyzer);
        if (ranges.isEmpty()) {
            ranges = looseRanges(text, lowerTerms(terms));
        }
        return render(text, ranges);
    }

    /** 词边界对齐的命中区间：把相邻词项拼接后与查询词比较，最长优先。 */
    private static List<int[]> tokenRanges(String text, List<String> terms, Analyzer analyzer) {
        List<String> wanted = new ArrayList<>();
        for (String t : lowerTerms(terms)) {
            wanted.add(t);
        }
        if (wanted.isEmpty() || analyzer == null) {
            return List.of();
        }
        List<Tok> toks = tokenize(text, analyzer);
        List<int[]> ranges = new ArrayList<>();
        int i = 0;
        while (i < toks.size()) {
            int matchedEnd = -1;
            StringBuilder sb = new StringBuilder();
            for (int j = i; j < toks.size() && j < i + 8; j++) {
                sb.append(toks.get(j).term());
                if (sb.length() > 32) {
                    break;
                }
                if (wanted.contains(sb.toString().toLowerCase(Locale.ROOT))) {
                    matchedEnd = j;
                }
            }
            if (matchedEnd >= 0) {
                ranges.add(new int[]{toks.get(i).start(), toks.get(matchedEnd).end()});
                i = matchedEnd + 1;
            } else {
                i++;
            }
        }
        return ranges;
    }

    private static List<Tok> tokenize(String text, Analyzer analyzer) {
        List<Tok> out = new ArrayList<>();
        try (TokenStream ts = analyzer.tokenStream("content", text)) {
            CharTermAttribute term = ts.addAttribute(CharTermAttribute.class);
            OffsetAttribute offset = ts.addAttribute(OffsetAttribute.class);
            ts.reset();
            while (ts.incrementToken()) {
                out.add(new Tok(term.toString(), offset.startOffset(), offset.endOffset()));
            }
            ts.end();
        } catch (IOException e) {
            // 分词失败时退回子串高亮
        }
        return out;
    }

    /**
     * 子串兜底高亮：仅用于单字查询。
     * 多字词项若不在词边界上就放弃高亮，避免「搜索引擎」里的「索引」被误标。
     */
    private static List<int[]> looseRanges(String text, List<String> terms) {
        List<int[]> ranges = new ArrayList<>();
        if (terms.isEmpty()) {
            return ranges;
        }
        String lower = text.toLowerCase(Locale.ROOT);
        for (String term : terms) {
            if (term.length() != 1) {
                continue;
            }
            int from = 0;
            while (from < lower.length() && ranges.size() < 60) {
                int idx = lower.indexOf(term, from);
                if (idx < 0) {
                    break;
                }
                ranges.add(new int[]{idx, idx + 1});
                from = idx + 1;
            }
        }
        return ranges;
    }

    private static String render(String text, List<int[]> ranges) {
        if (ranges.isEmpty()) {
            return escape(text);
        }
        List<int[]> sorted = new ArrayList<>(ranges);
        sorted.sort(Comparator.comparingInt((int[] r) -> r[0]).thenComparingInt(r -> -r[1]));
        List<int[]> merged = new ArrayList<>();
        for (int[] r : sorted) {
            if (r[0] >= text.length()) {
                continue;
            }
            int end = Math.min(r[1], text.length());
            if (!merged.isEmpty()) {
                int[] last = merged.get(merged.size() - 1);
                if (r[0] <= last[1]) {
                    last[1] = Math.max(last[1], end);
                    continue;
                }
            }
            merged.add(new int[]{r[0], end});
        }
        StringBuilder sb = new StringBuilder(text.length() + 32);
        int cursor = 0;
        for (int[] r : merged) {
            if (r[0] > cursor) {
                sb.append(escape(text.substring(cursor, r[0])));
            }
            sb.append("<em>").append(escape(text.substring(r[0], r[1]))).append("</em>");
            cursor = r[1];
        }
        if (cursor < text.length()) {
            sb.append(escape(text.substring(cursor)));
        }
        return sb.toString();
    }

    public static String escape(String s) {
        if (s == null) {
            return "";
        }
        StringBuilder sb = new StringBuilder(s.length() + 16);
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            switch (c) {
                case '&' -> sb.append("&amp;");
                case '<' -> sb.append("&lt;");
                case '>' -> sb.append("&gt;");
                case '"' -> sb.append("&quot;");
                case '\'' -> sb.append("&#39;");
                default -> sb.append(c);
            }
        }
        return sb.toString();
    }

    private static List<String> lowerTerms(List<String> terms) {
        if (terms == null || terms.isEmpty()) {
            return List.of();
        }
        List<String> out = new ArrayList<>();
        for (String t : terms) {
            if (t == null) {
                continue;
            }
            String s = t.trim().toLowerCase(Locale.ROOT);
            if (!s.isEmpty() && !out.contains(s)) {
                out.add(s);
            }
        }
        out.sort(Comparator.comparingInt(String::length).reversed());
        return out;
    }

    private static List<Integer> occurrences(String lower, List<String> terms) {
        List<Integer> pos = new ArrayList<>();
        for (String t : terms) {
            int from = 0;
            while (pos.size() < 200) {
                int idx = lower.indexOf(t, from);
                if (idx < 0) {
                    break;
                }
                pos.add(idx);
                from = idx + Math.max(1, t.length());
            }
        }
        return pos;
    }

    private static int countIn(String lower, List<String> terms, int start, int end) {
        int count = 0;
        for (String t : terms) {
            int idx = lower.indexOf(t, start);
            while (idx >= 0 && idx < end) {
                count++;
                idx = lower.indexOf(t, idx + Math.max(1, t.length()));
            }
        }
        return count;
    }

    private static int alignStart(String text, int start) {
        if (start <= 0) {
            return 0;
        }
        for (int i = start; i < Math.min(text.length(), start + 24); i++) {
            char c = text.charAt(i);
            if (c == '。' || c == '！' || c == '？' || c == '；' || c == '!' || c == '?' || c == ';') {
                return i + 1;
            }
        }
        return start;
    }
}
