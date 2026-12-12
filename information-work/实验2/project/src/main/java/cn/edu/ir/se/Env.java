package cn.edu.ir.se;

import java.nio.file.Path;
import java.nio.file.Paths;

/** 全局路径配置：默认使用工作目录下的 data/，可用 -Ddata.dir=... 覆盖。 */
public final class Env {

    public static final Path DATA = Paths.get(System.getProperty("data.dir", "data")).toAbsolutePath().normalize();
    /** 抓取得到的原始网页（UTF-8 HTML），同时作为快照来源。 */
    public static final Path PAGES = DATA.resolve("pages");
    /** 每行一条抓取元数据的 jsonl。 */
    public static final Path META = DATA.resolve("meta.jsonl");
    /** Lucene 索引目录。 */
    public static final Path INDEX = DATA.resolve("index");
    /** 演示用示例站点根目录。 */
    public static final Path SEED = DATA.resolve("seed");
    /** 实验数据输出目录（bench/search 结果 CSV）。 */
    public static final Path OUT = DATA.resolve("out");

    private Env() {
    }
}
