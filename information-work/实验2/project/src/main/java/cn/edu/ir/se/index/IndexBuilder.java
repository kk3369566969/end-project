package cn.edu.ir.se.index;

import cn.edu.ir.se.Env;
import cn.edu.ir.se.preprocess.HtmlProcessor;
import cn.edu.ir.se.util.Log;
import cn.edu.ir.se.util.Util;
import org.apache.lucene.analysis.Analyzer;
import org.apache.lucene.document.Document;
import org.apache.lucene.document.Field;
import org.apache.lucene.document.StoredField;
import org.apache.lucene.document.StringField;
import org.apache.lucene.document.TextField;
import org.apache.lucene.index.IndexWriter;
import org.apache.lucene.index.IndexWriterConfig;
import org.apache.lucene.index.Term;
import org.apache.lucene.store.Directory;
import org.apache.lucene.store.FSDirectory;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * 索引构建模块：读取爬虫落盘的原始网页 → 预处理 → 生成 Lucene 文档 → 写入索引。
 *
 * <p>以 url 作为文档主键调用 {@code updateDocument}，因此重复抓取同名页面不会产生重复文档，
 * 支持「增量索引」；传 rebuild=true 则清空重建，用于实验对比。
 */
public final class IndexBuilder {

    /** 建索引统计，直接服务于「索引构建效率」分析。 */
    public record BuildReport(
            int docs,
            int processedPages,
            long millis,
            long indexBytes,
            double avgTextChars,
            double avgNoise,
            long totalTextChars) {
    }

    private IndexBuilder() {
    }

    public static BuildReport build(boolean rebuild) throws IOException {
        return build(Env.PAGES, Env.INDEX, rebuild, true);
    }

    /**
     * 指定页面目录与索引目录构建索引（bench 实验会用到）。
     *
     * @param pagesDir  存放原始 HTML 的目录
     * @param indexDir  Lucene 索引输出目录
     * @param rebuild   true 表示清空重建
     * @param persist   是否把构建报告写到 data/out（仅主线构建需要）
     */
    public static BuildReport build(Path pagesDir, Path indexDir, boolean rebuild, boolean persist) throws IOException {
        Util.ensureDir(indexDir);
        Util.ensureDir(Env.OUT);

        Map<String, MetaStore.Meta> metaMap = MetaStore.load();
        List<Path> pageFiles = listPages(pagesDir);

        long start = System.currentTimeMillis();
        int docs = 0;
        int processed = 0;
        long textChars = 0;
        double noiseSum = 0;

        Analyzer analyzer = IndexSchema.analyzer();
        IndexWriterConfig conf = new IndexWriterConfig(analyzer);
        conf.setOpenMode(rebuild ? IndexWriterConfig.OpenMode.CREATE : IndexWriterConfig.OpenMode.CREATE_OR_APPEND);
        conf.setRAMBufferSizeMB(256);

        try (Directory dir = FSDirectory.open(indexDir);
             IndexWriter writer = new IndexWriter(dir, conf)) {

            for (Path file : pageFiles) {
                String id = fileNameId(file);
                MetaStore.Meta meta = metaMap.get(id);
                String url = meta != null ? meta.url() : "file:///" + file.toAbsolutePath().toString().replace('\\', '/');
                String host = meta != null ? meta.host() : "local";

                String html;
                try {
                    html = Files.readString(file, StandardCharsets.UTF_8);
                } catch (Exception e) {
                    Log.warn("跳过无法读取的页面 %s: %s", file.getFileName(), e.getMessage());
                    continue;
                }

                HtmlProcessor.ParsedPage page = HtmlProcessor.process(html, url);
                if (page.textChars() < 20) {
                    Log.warn("跳过正文过短的页面 %s (%d 字)", url, page.textChars());
                    continue;
                }

                Document doc = toDocument(id, url, host, meta, page);
                writer.updateDocument(new Term(IndexSchema.URL, url), doc);
                docs++;
                processed++;
                textChars += page.textChars();
                noiseSum += page.noiseRatio();

                if (docs % 50 == 0) {
                    Log.info("已索引 %d 篇", docs);
                }
            }

            writer.commit();
            writer.forceMerge(1);
            writer.commit();
        }

        long millis = System.currentTimeMillis() - start;
        long indexBytes = Util.dirSize(indexDir);
        BuildReport report = new BuildReport(
                docs, processed, millis, indexBytes,
                docs == 0 ? 0 : (double) textChars / docs,
                docs == 0 ? 0 : noiseSum / docs,
                textChars);

        Log.info("索引完成：%d 篇 / %d ms / 索引 %s / 平均正文 %.0f 字 / 平均噪声占比 %.1f%%",
                docs, millis, Util.humanSize(indexBytes), report.avgTextChars(), report.avgNoise() * 100);
        if (persist) {
            writeReport(report);
        }
        return report;
    }

    private static Document toDocument(String id, String url, String host,
                                       MetaStore.Meta meta, HtmlProcessor.ParsedPage page) {
        Document doc = new Document();
        doc.add(new StringField(IndexSchema.ID, id, Field.Store.YES));
        doc.add(new StringField(IndexSchema.URL, url, Field.Store.YES));
        doc.add(new StringField(IndexSchema.HOST, host, Field.Store.YES));
        doc.add(new TextField(IndexSchema.TITLE, safe(page.title()), Field.Store.YES));
        doc.add(new TextField(IndexSchema.DESCRIPTION, safe(page.description()), Field.Store.YES));
        doc.add(new TextField(IndexSchema.CONTENT, safe(page.text()), Field.Store.YES));
        doc.add(new TextField(IndexSchema.TITLE_CJK, safe(page.title()), Field.Store.NO));
        doc.add(new TextField(IndexSchema.CONTENT_CJK, safe(page.text()), Field.Store.NO));
        doc.add(new StoredField(IndexSchema.FETCH_TIME, meta != null ? meta.fetchTime() : 0L));
        doc.add(new StoredField(IndexSchema.DEPTH, meta != null ? meta.depth() : 0));
        doc.add(new StoredField(IndexSchema.BYTES, meta != null ? meta.bytes() : 0L));
        doc.add(new StoredField(IndexSchema.NOISE, page.noiseRatio()));
        doc.add(new StoredField(IndexSchema.TEXT_CHARS, page.textChars()));
        return doc;
    }

    private static String safe(String s) {
        return s == null ? "" : s;
    }

    private static List<Path> listPages(Path pagesDir) throws IOException {
        if (!Files.isDirectory(pagesDir)) {
            return new ArrayList<>();
        }
        try (var stream = Files.list(pagesDir)) {
            return stream.filter(p -> p.getFileName().toString().endsWith(".html")).sorted().toList();
        }
    }

    private static String fileNameId(Path file) {
        String name = file.getFileName().toString();
        return name.endsWith(".html") ? name.substring(0, name.length() - 5) : name;
    }

    private static void writeReport(BuildReport r) {
        String json = "{"
                + "\"docs\":" + r.docs()
                + ",\"millis\":" + r.millis()
                + ",\"indexBytes\":" + r.indexBytes()
                + ",\"avgTextChars\":" + String.format(Locale.ROOT, "%.1f", r.avgTextChars())
                + ",\"avgNoise\":" + String.format(Locale.ROOT, "%.4f", r.avgNoise())
                + ",\"totalTextChars\":" + r.totalTextChars()
                + ",\"builtAt\":" + System.currentTimeMillis()
                + "}";
        try {
            Files.writeString(Env.OUT.resolve("last-build.json"), json, StandardCharsets.UTF_8);
        } catch (IOException e) {
            Log.warn("写入建索引报告失败: %s", e.getMessage());
        }
    }

    /** 读取上次构建报告（供页面展示），文件不存在时返回 null。 */
    public static String lastBuildJson() {
        try {
            Path p = Env.OUT.resolve("last-build.json");
            return Files.exists(p) ? Files.readString(p, StandardCharsets.UTF_8) : null;
        } catch (IOException e) {
            return null;
        }
    }

}
