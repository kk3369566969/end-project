package cn.edu.ir.se.search;

import cn.edu.ir.se.Env;
import cn.edu.ir.se.index.IndexSchema;
import cn.edu.ir.se.util.Util;
import org.apache.lucene.analysis.Analyzer;
import org.apache.lucene.analysis.TokenStream;
import org.apache.lucene.analysis.cjk.CJKAnalyzer;
import org.apache.lucene.analysis.cn.smart.SmartChineseAnalyzer;
import org.apache.lucene.analysis.tokenattributes.CharTermAttribute;
import org.apache.lucene.document.Document;
import org.apache.lucene.index.DirectoryReader;
import org.apache.lucene.index.IndexReader;
import org.apache.lucene.index.Term;
import org.apache.lucene.queryparser.classic.MultiFieldQueryParser;
import org.apache.lucene.queryparser.classic.QueryParser;
import org.apache.lucene.search.BooleanClause;
import org.apache.lucene.search.BooleanQuery;
import org.apache.lucene.search.BoostQuery;
import org.apache.lucene.search.FuzzyQuery;
import org.apache.lucene.search.IndexSearcher;
import org.apache.lucene.search.MatchAllDocsQuery;
import org.apache.lucene.search.PhraseQuery;
import org.apache.lucene.search.Query;
import org.apache.lucene.search.ScoreDoc;
import org.apache.lucene.search.SearcherFactory;
import org.apache.lucene.search.SearcherManager;
import org.apache.lucene.search.TermQuery;
import org.apache.lucene.search.TopDocs;
import org.apache.lucene.search.WildcardQuery;
import org.apache.lucene.search.similarities.BM25Similarity;
import org.apache.lucene.store.Directory;
import org.apache.lucene.store.FSDirectory;

import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicLong;

/**
 * 检索服务：把用户输入翻译成 Lucene Query，执行检索并组装摘要、分页结果。
 *
 * <p>五种查询模式的实现对应实验「不同种类查询的性能/准确度对比」：
 * <ul>
 *   <li>AUTO —— MultiFieldQueryParser（title^3 / description^1.5 / content），中文分词；</li>
 *   <li>PHRASE —— 词项位置相邻的 PhraseQuery（slop=1 容忍一个词间隔）；</li>
 *   <li>BOOLEAN —— 直接使用查询语法，支持 AND/OR/NOT 与字段限定；</li>
 *   <li>SUBSTRING —— CJK 二元切分字段上的短语查询，等价于字符级子串匹配，支持 * 通配；</li>
 *   <li>FUZZY —— 编辑距离容错的 FuzzyQuery（短词 1，长词 2）。</li>
 * </ul>
 */
public final class SearchService implements AutoCloseable {

    public record Stats(int docs, long indexBytes, long queryCount, double avgQueryMs,
                        String analyzer, String similarity, boolean ready) {
    }

    private static final String[] AUTO_FIELDS = {
            IndexSchema.TITLE, IndexSchema.CONTENT, IndexSchema.DESCRIPTION};
    private static final Map<String, Float> BOOSTS = Map.of(
            IndexSchema.TITLE, 3.0f,
            IndexSchema.DESCRIPTION, 1.5f,
            IndexSchema.CONTENT, 1.0f);

    private final Directory dir;
    private final SearcherManager manager;
    private final Analyzer analyzer;
    private final Analyzer smartcn;
    private final Analyzer cjk;
    private final AtomicLong queryCount = new AtomicLong();
    private final AtomicLong queryMsSum = new AtomicLong();

    public SearchService() throws IOException {
        Util.ensureDir(Env.INDEX);
        this.dir = FSDirectory.open(Env.INDEX);
        this.analyzer = IndexSchema.analyzer();
        this.smartcn = new SmartChineseAnalyzer();
        this.cjk = new CJKAnalyzer();

        float k1 = Float.parseFloat(System.getProperty("bm25.k1", "1.2"));
        float b = Float.parseFloat(System.getProperty("bm25.b", "0.75"));

        this.manager = DirectoryReader.indexExists(dir)
                ? new SearcherManager(dir, new SearcherFactory() {
                    @Override
                    public IndexSearcher newSearcher(IndexReader reader, IndexReader previous) {
                        IndexSearcher searcher = new IndexSearcher(reader);
                        searcher.setSimilarity(new BM25Similarity(k1, b));
                        return searcher;
                    }
                })
                : null;
    }

    public boolean ready() {
        return manager != null;
    }

    public void refresh() throws IOException {
        if (manager != null) {
            manager.maybeRefreshBlocking();
        }
    }

    /**
     * 预热：首次检索往往要等待索引加载与 JIT 编译，耗时会虚高（可达数百毫秒）。
     * 服务启动时先跑几次真实查询，让界面展示的耗时接近稳定状态。
     */
    public void warmup() {
        if (manager == null) {
            return;
        }
        IndexSearcher searcher = null;
        try {
            manager.maybeRefresh();
            searcher = manager.acquire();
            Query sample = buildQuery("信息检索 索引", QueryMode.AUTO, false);
            for (int i = 0; i < 3; i++) {
                searcher.search(new MatchAllDocsQuery(), 10);
                if (sample != null) {
                    searcher.search(sample, 10);
                }
            }
        } catch (Exception e) {
            // 预热失败不影响正常服务
        } finally {
            if (searcher != null) {
                try {
                    manager.release(searcher);
                } catch (IOException ignored) {
                }
            }
        }
    }

    public Result search(String rawQuery, QueryMode mode, int page, int size, boolean andMode) {
        long t0 = System.nanoTime();
        String q = rawQuery == null ? "" : rawQuery.trim().replaceAll("\\s{2,}", " ");
        int p = Math.max(1, page);
        int s = Math.min(50, Math.max(1, size));

        if (q.isEmpty()) {
            return Result.empty(q, mode, p, s, 0, null);
        }
        if (q.length() > 200) {
            q = q.substring(0, 200);
        }
        if (manager == null) {
            return Result.empty(q, mode, p, s, 0, "索引尚未构建：请先运行抓取与建索引（或执行 demo）");
        }

        Query query;
        try {
            query = buildQuery(q, mode, andMode);
        } catch (Exception e) {
            return Result.empty(q, mode, p, s, elapsedMs(t0), "查询解析失败：" + rootMessage(e));
        }
        if (query == null) {
            return Result.empty(q, mode, p, s, elapsedMs(t0), null);
        }

        IndexSearcher searcher = null;
        try {
            manager.maybeRefresh();
            searcher = manager.acquire();
            int from = (p - 1) * s;
            int need = Math.min(1000, from + s);
            TopDocs td = searcher.search(query, need);
            boolean fallback = false;

            // 召回兜底：中文分词器的切分结果在建索引与查询时可能不一致
            // （如「中文分词」索引时切成 中文|分|词，查询时切成 中文|分词），
            // 导致严格查询零命中。此时自动降级为二元切分的子串查询，保证召回。
            if (td.totalHits.value == 0 && mode != QueryMode.SUBSTRING) {
                Query fb = substringQuery(q);
                if (fb != null) {
                    TopDocs tdFb = searcher.search(fb, need);
                    if (tdFb.totalHits.value > 0) {
                        query = fb;
                        td = tdFb;
                        fallback = true;
                    }
                }
            }

            List<String> terms = highlightTerms(q);

            List<Hit> hits = new ArrayList<>();
            ScoreDoc[] scoreDocs = td.scoreDocs;
            for (int i = from; i < scoreDocs.length; i++) {
                Document d = searcher.storedFields().document(scoreDocs[i].doc);
                hits.add(toHit(d, scoreDocs[i].score, terms));
            }

            long took = elapsedMs(t0);
            long total = td.totalHits.value;
            int totalPages = total == 0 ? 0 : (int) ((total + s - 1) / s);
            queryCount.incrementAndGet();
            queryMsSum.addAndGet(took);
            return new Result(q, mode, p, s, total, totalPages, took, query.toString(), null, fallback, hits);
        } catch (IOException e) {
            return Result.empty(q, mode, p, s, elapsedMs(t0), "检索异常：" + rootMessage(e));
        } finally {
            if (searcher != null) {
                try {
                    manager.release(searcher);
                } catch (IOException ignored) {
                }
            }
        }
    }

    private Hit toHit(Document d, float score, List<String> terms) {
        String content = d.get(IndexSchema.CONTENT);
        String description = d.get(IndexSchema.DESCRIPTION);
        String snippet = Snippet.snippet(content, terms, 160, smartcn);
        if (snippet.isBlank()) {
            snippet = Snippet.snippet(description, terms, 160, smartcn);
        }
        String title = d.get(IndexSchema.TITLE);
        return new Hit(
                d.get(IndexSchema.ID),
                d.get(IndexSchema.URL),
                d.get(IndexSchema.HOST),
                Snippet.highlight(title == null || title.isBlank() ? d.get(IndexSchema.URL) : title, terms, smartcn),
                snippet,
                score,
                numberOrZero(d.get(IndexSchema.FETCH_TIME)),
                (int) numberOrZero(d.get(IndexSchema.DEPTH)),
                Double.parseDouble(d.get(IndexSchema.NOISE) == null ? "0" : d.get(IndexSchema.NOISE)),
                (int) numberOrZero(d.get(IndexSchema.TEXT_CHARS)));
    }

    // --------------------------------------------------------------- 查询构造

    Query buildQuery(String q, QueryMode mode, boolean andMode) throws Exception {
        return switch (mode) {
            case AUTO -> autoQuery(q, andMode);
            case PHRASE -> phraseModeQuery(q);
            case BOOLEAN -> booleanQuery(q);
            case SUBSTRING -> substringQuery(q);
            case FUZZY -> fuzzyQuery(q, andMode);
        };
    }

    private Query autoQuery(String q, boolean andMode) throws Exception {
        MultiFieldQueryParser parser = new MultiFieldQueryParser(AUTO_FIELDS, analyzer, BOOSTS);
        parser.setDefaultOperator(andMode
                ? QueryParser.Operator.AND
                : QueryParser.Operator.OR);
        parser.setAllowLeadingWildcard(false);
        // 中文分词常把「倒排索引」切成「倒 排 索引」，若逐词 OR 会大量命中单字。
        // 开启自动短语生成后，相邻词项会合并为短语查询，显著提升智能模式的精度。
        parser.setSplitOnWhitespace(true);
        parser.setAutoGeneratePhraseQueries(true);
        return parser.parse(QueryParser.escape(q));
    }

    private Query booleanQuery(String q) throws Exception {
        MultiFieldQueryParser parser = new MultiFieldQueryParser(AUTO_FIELDS, analyzer, BOOSTS);
        // 布尔检索的典型语义：默认要求同时包含全部词项，用 OR / NOT 显式放宽或排除
        parser.setDefaultOperator(QueryParser.Operator.AND);
        parser.setAllowLeadingWildcard(false);
        // 与智能模式一致：单个连续中文串（如「倒排索引」）分词后合并为短语，避免拆成单字
        parser.setSplitOnWhitespace(true);
        parser.setAutoGeneratePhraseQueries(true);
        // 不转义：允许用户使用 AND/OR/NOT、+/-、引号短语、title: 字段限定
        return parser.parse(q);
    }

    private Query phraseModeQuery(String q) throws IOException {
        BooleanQuery.Builder outer = new BooleanQuery.Builder();
        int clauses = 0;
        Query titlePhrase = phraseQuery(IndexSchema.TITLE, q, 1);
        if (titlePhrase != null) {
            outer.add(new BoostQuery(titlePhrase, 3.0f), BooleanClause.Occur.SHOULD);
            clauses++;
        }
        Query contentPhrase = phraseQuery(IndexSchema.CONTENT, q, 1);
        if (contentPhrase != null) {
            outer.add(contentPhrase, BooleanClause.Occur.SHOULD);
            clauses++;
        }
        Query descPhrase = phraseQuery(IndexSchema.DESCRIPTION, q, 1);
        if (descPhrase != null) {
            outer.add(new BoostQuery(descPhrase, 1.5f), BooleanClause.Occur.SHOULD);
            clauses++;
        }
        if (clauses == 0) {
            return null;
        }
        outer.setMinimumNumberShouldMatch(1);
        return outer.build();
    }

    private Query substringQuery(String q) throws IOException {
        String[] segments = q.split("[\\s*?＊？]+");
        List<Query> parts = new ArrayList<>();
        for (String seg : segments) {
            if (seg.isBlank()) {
                continue;
            }
            Query part = substringSegment(seg);
            if (part != null) {
                parts.add(part);
            }
        }
        if (parts.isEmpty()) {
            return null;
        }
        if (parts.size() == 1) {
            return parts.get(0);
        }
        BooleanQuery.Builder outer = new BooleanQuery.Builder();
        for (Query part : parts) {
            outer.add(part, BooleanClause.Occur.MUST);
        }
        return outer.build();
    }

    private Query substringSegment(String seg) throws IOException {
        if (seg.length() == 1) {
            // 单字：二元索引中没有单字词项，退化为前后缀通配
            BooleanQuery.Builder b = new BooleanQuery.Builder();
            b.add(new BoostQuery(new WildcardQuery(new Term(IndexSchema.TITLE_CJK, seg + "*")), 3.0f), BooleanClause.Occur.SHOULD);
            b.add(new BoostQuery(new WildcardQuery(new Term(IndexSchema.TITLE_CJK, "*" + seg)), 3.0f), BooleanClause.Occur.SHOULD);
            b.add(new WildcardQuery(new Term(IndexSchema.CONTENT_CJK, seg + "*")), BooleanClause.Occur.SHOULD);
            b.add(new WildcardQuery(new Term(IndexSchema.CONTENT_CJK, "*" + seg)), BooleanClause.Occur.SHOULD);
            b.setMinimumNumberShouldMatch(1);
            return b.build();
        }
        BooleanQuery.Builder b = new BooleanQuery.Builder();
        int clauses = 0;
        Query titlePhrase = phraseQuery(IndexSchema.TITLE_CJK, seg, 0);
        if (titlePhrase != null) {
            b.add(new BoostQuery(titlePhrase, 3.0f), BooleanClause.Occur.SHOULD);
            clauses++;
        }
        Query contentPhrase = phraseQuery(IndexSchema.CONTENT_CJK, seg, 0);
        if (contentPhrase != null) {
            b.add(contentPhrase, BooleanClause.Occur.SHOULD);
            clauses++;
        }
        if (clauses == 0) {
            return null;
        }
        b.setMinimumNumberShouldMatch(1);
        return b.build();
    }

    /**
     * 模糊检索：在 CJK 二元字段上做字符级编辑距离匹配。
     *
     * <p>中文的错别字往往发生在单字层面（如「检所」→「检索」），若在词级做模糊匹配，
     * 分词器会先把这个错词切成无意义的片段而失效。改用二元切分后，「检索」被切为
     * 「检索」这一 bigram，错字版本的 bigram 与它编辑距离为 1，可以正确召回；
     * 再用 minShouldMatch 控制「多数 bigram 命中即可」，避免召回爆炸。
     */
    private Query fuzzyQuery(String q, boolean andMode) throws IOException {
        List<String> grams = analyze(cjk, IndexSchema.CONTENT_CJK, q);
        if (grams.isEmpty()) {
            return null;
        }
        BooleanQuery.Builder outer = new BooleanQuery.Builder();
        for (String gram : grams) {
            int edits = gram.length() <= 4 ? 1 : 2;
            BooleanQuery.Builder per = new BooleanQuery.Builder();
            per.add(new BoostQuery(new FuzzyQuery(new Term(IndexSchema.TITLE_CJK, gram), edits, 1), 3.0f),
                    BooleanClause.Occur.SHOULD);
            per.add(new FuzzyQuery(new Term(IndexSchema.CONTENT_CJK, gram), edits, 1),
                    BooleanClause.Occur.SHOULD);
            per.setMinimumNumberShouldMatch(1);
            outer.add(per.build(), andMode ? BooleanClause.Occur.MUST : BooleanClause.Occur.SHOULD);
        }
        if (!andMode) {
            int minShould = Math.max(1, (int) Math.ceil(grams.size() * 0.6));
            outer.setMinimumNumberShouldMatch(minShould);
        }
        return outer.build();
    }

    private Query phraseQuery(String field, String text, int slop) throws IOException {
        Analyzer a = field.endsWith("_cjk") ? cjk : analyzer;
        List<String> tokens = analyze(a, field, text);
        if (tokens.isEmpty()) {
            return null;
        }
        if (tokens.size() == 1) {
            return new TermQuery(new Term(field, tokens.get(0)));
        }
        PhraseQuery.Builder builder = new PhraseQuery.Builder();
        builder.setSlop(slop);
        for (int i = 0; i < tokens.size(); i++) {
            builder.add(new Term(field, tokens.get(i)), i);
        }
        return builder.build();
    }

    // ------------------------------------------------------------------ 其它

    private List<String> highlightTerms(String q) {
        LinkedHashSet<String> terms = new LinkedHashSet<>();
        String plain = q.replaceAll("[+\\-\\[\\]{}()\"~^:\\\\/]", " ").trim();
        for (String piece : plain.split("[\\s*?＊？]+")) {
            if (piece.length() >= 2) {
                terms.add(piece);
            }
        }
        for (String token : analyze(smartcn, IndexSchema.CONTENT, plain)) {
            if (token.length() >= 2) {
                terms.add(token);
            }
        }
        List<String> out = new ArrayList<>();
        for (String t : terms) {
            String lower = t.toLowerCase();
            if (lower.equals("and") || lower.equals("or") || lower.equals("not")) {
                continue;
            }
            out.add(t);
            if (out.size() >= 16) {
                break;
            }
        }
        return out;
    }

    private List<String> analyze(Analyzer a, String field, String text) {
        List<String> tokens = new ArrayList<>();
        if (text == null || text.isBlank()) {
            return tokens;
        }
        try (TokenStream ts = a.tokenStream(field, text)) {
            CharTermAttribute term = ts.addAttribute(CharTermAttribute.class);
            ts.reset();
            while (ts.incrementToken()) {
                String t = term.toString();
                if (!t.isBlank()) {
                    tokens.add(t);
                }
            }
            ts.end();
        } catch (IOException e) {
            // 分析失败时返回已收集的词项
        }
        return tokens;
    }

    public Stats stats() {
        int docs = 0;
        if (manager != null) {
            IndexSearcher s = null;
            try {
                s = manager.acquire();
                docs = s.getIndexReader().numDocs();
            } catch (IOException ignored) {
            } finally {
                if (s != null) {
                    try {
                        manager.release(s);
                    } catch (IOException ignored) {
                    }
                }
            }
        }
        long count = queryCount.get();
        double avg = count == 0 ? 0 : (double) queryMsSum.get() / count;
        return new Stats(docs, Util.dirSize(Env.INDEX), count, avg,
                "SmartChineseAnalyzer + CJKAnalyzer(bigram)",
                "BM25(k1=" + System.getProperty("bm25.k1", "1.2")
                        + ", b=" + System.getProperty("bm25.b", "0.75") + ")",
                manager != null);
    }

    private static long elapsedMs(long t0) {
        return Math.max(0, (System.nanoTime() - t0) / 1_000_000);
    }

    private static long numberOrZero(String s) {
        try {
            return s == null ? 0 : Long.parseLong(s);
        } catch (NumberFormatException e) {
            return 0;
        }
    }

    private static String rootMessage(Throwable t) {
        Throwable cur = t;
        while (cur.getCause() != null && cur.getCause() != cur) {
            cur = cur.getCause();
        }
        String msg = cur.getMessage();
        return msg == null ? cur.getClass().getSimpleName() : msg;
    }

    @Override
    public void close() throws IOException {
        if (manager != null) {
            manager.close();
        }
        analyzer.close();
        smartcn.close();
        cjk.close();
        dir.close();
    }
}
