package cn.edu.ir.se.search;

import java.util.List;

/** 一次查询的完整结果（含分页、耗时与降级信息）。 */
public record Result(
        String query,
        QueryMode mode,
        int page,
        int size,
        long total,
        int totalPages,
        long tookMs,
        String luceneQuery,
        String error,
        boolean fallback,
        List<Hit> hits) {

    public static Result empty(String query, QueryMode mode, int page, int size, long tookMs, String error) {
        return new Result(query, mode, page, size, 0, 0, tookMs, "", error, false, List.of());
    }
}
