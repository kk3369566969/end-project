package cn.edu.ir.se.search;

import java.util.List;

/** 单条检索结果。 */
public record Hit(
        String id,
        String url,
        String host,
        String title,
        String snippet,
        float score,
        long fetchTime,
        int depth,
        double noise,
        int chars) {

    public String snapshotUrl() {
        return "/snapshot?id=" + id;
    }
}
