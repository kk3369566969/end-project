package cn.edu.ir.se.search;

import java.util.Locale;

/** 查询模式：对应实验要求的「不同种类的查询」对比。 */
public enum QueryMode {

    AUTO("auto", "智能", "多字段加权 + 中文分词，默认或语义（OR），最接近商业搜索引擎体验"),
    PHRASE("phrase", "短语", "词项必须相邻出现（短语查询），精度高、召回低"),
    BOOLEAN("boolean", "布尔", "默认 AND（同时包含全部词），支持 AND / OR / NOT / +- 与 title: 字段限定"),
    SUBSTRING("substring", "子串/通配", "基于二元切分字段的连续子串匹配，不依赖分词词典"),
    FUZZY("fuzzy", "模糊", "字符级编辑距离容错（FuzzyQuery），用于错别字与近形词召回");

    private final String code;
    private final String label;
    private final String description;

    QueryMode(String code, String label, String description) {
        this.code = code;
        this.label = label;
        this.description = description;
    }

    public String code() {
        return code;
    }

    public String label() {
        return label;
    }

    public String description() {
        return description;
    }

    public static QueryMode of(String code) {
        if (code == null || code.isBlank()) {
            return AUTO;
        }
        String c = code.trim().toLowerCase(Locale.ROOT);
        for (QueryMode m : values()) {
            if (m.code.equals(c)) {
                return m;
            }
        }
        return AUTO;
    }
}
