import org.apache.lucene.index.DirectoryReader;
import org.apache.lucene.index.MultiTerms;
import org.apache.lucene.index.Terms;
import org.apache.lucene.index.TermsEnum;
import org.apache.lucene.store.FSDirectory;

import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.Locale;

/**
 * 导出单篇文档的正文长度 / 噪声占比，以及索引词表规模，供实验报告绘图使用。
 * 用法：java --class-path target/infoseek.jar tools/DumpStats.java
 */
public final class DumpStats {

    public static void main(String[] args) throws Exception {
        Path indexPath = Path.of(args.length > 0 ? args[0] : "data/index");
        Path outPath = Path.of(args.length > 1 ? args[1] : "data/out/perdoc.csv");

        try (DirectoryReader reader = DirectoryReader.open(FSDirectory.open(indexPath));
             PrintWriter out = new PrintWriter(outPath.toFile(), StandardCharsets.UTF_8)) {
            out.println("doc,title,textChars,noise,depth,bytes");
            double noiseSum = 0;
            long charsSum = 0;
            for (int i = 0; i < reader.numDocs(); i++) {
                var d = reader.storedFields().document(i);
                String title = d.get("title");
                int chars = d.get("textChars") == null ? 0 : Integer.parseInt(d.get("textChars"));
                double noise = d.get("noise") == null ? 0 : Double.parseDouble(d.get("noise"));
                String depth = d.get("depth");
                String bytes = d.get("bytes");
                noiseSum += noise;
                charsSum += chars;
                out.printf(Locale.ROOT, "%d,\"%s\",%d,%.4f,%s,%s%n",
                        i, title == null ? "" : title.replace('"', ' '), chars, noise,
                        depth == null ? "0" : depth, bytes == null ? "0" : bytes);
            }
            System.out.printf(Locale.ROOT, "docs=%d avgChars=%.1f avgNoise=%.4f totalChars=%d%n",
                    reader.numDocs(), charsSum / (double) reader.numDocs(),
                    noiseSum / reader.numDocs(), charsSum);

            String[] fields = {"content", "title", "content_cjk"};
            for (String f : fields) {
                Terms terms = MultiTerms.getTerms(reader, f);
                if (terms == null) {
                    System.out.println("field=" + f + " terms=0 postings=0");
                    continue;
                }
                TermsEnum te = terms.iterator();
                long postings = 0;
                long unique = 0;
                while (te.next() != null) {
                    postings += te.docFreq();
                    unique++;
                }
                System.out.printf(Locale.ROOT, "field=%s terms=%d postings=%d%n", f, unique, postings);
            }
            System.out.println("maxDoc=" + reader.maxDoc() + " numDocs=" + reader.numDocs());
        }
    }
}
