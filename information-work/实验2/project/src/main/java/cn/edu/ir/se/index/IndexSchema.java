package cn.edu.ir.se.index;

import org.apache.lucene.analysis.Analyzer;
import org.apache.lucene.analysis.cjk.CJKAnalyzer;
import org.apache.lucene.analysis.cn.smart.SmartChineseAnalyzer;
import org.apache.lucene.analysis.miscellaneous.PerFieldAnalyzerWrapper;

import java.util.Map;

/** 索引字段约定与分词器配置。 */
public final class IndexSchema {

    public static final String ID = "id";
    public static final String URL = "url";
    public static final String HOST = "host";
    public static final String TITLE = "title";
    public static final String TITLE_CJK = "title_cjk";
    public static final String DESCRIPTION = "description";
    public static final String CONTENT = "content";
    public static final String CONTENT_CJK = "content_cjk";
    public static final String FETCH_TIME = "fetchTime";
    public static final String DEPTH = "depth";
    public static final String BYTES = "bytes";
    public static final String NOISE = "noise";
    public static final String TEXT_CHARS = "textChars";

    private IndexSchema() {
    }

    /**
     * 字段级分词方案：
     * <ul>
     *   <li>title / description / content —— SmartChineseAnalyzer（HMM + 词典的中文分词），
     *       用于常规检索、短语检索与布尔检索；</li>
     *   <li>title_cjk / content_cjk —— CJKAnalyzer（二元切分 bigram），
     *       用于子串/通配与模糊检索，中文不依赖词典也能命中。</li>
     * </ul>
     */
    public static Analyzer analyzer() {
        return new PerFieldAnalyzerWrapper(
                new SmartChineseAnalyzer(),
                Map.of(TITLE_CJK, new CJKAnalyzer(), CONTENT_CJK, new CJKAnalyzer()));
    }
}
