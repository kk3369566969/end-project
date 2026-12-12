package com.peerreview.common;

import java.awt.Desktop;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.Locale;
import java.util.Set;
import java.util.UUID;

/**
 * 自制文件工具：附件的类型/大小校验、落盘、删除与打开。
 *
 * <p>作业文档与学生提交的文档都走这里，避免每处再写一遍「判断存在、判大小、判后缀、复制、改名」。
 * 落盘路径相对应用根目录（{@code data/attachments/<分类>/}），数据库只存相对路径，
 * 这样整个项目目录拷走后附件仍然找得到。</p>
 *
 * <p>与业务无关：它不知道「作业」「提交」是什么，只接收一个分类字符串。</p>
 */
public final class FileStore {

    /** 单个附件上限：10 MB。课程作业文本类文档足够，也避免误传大压缩包。 */
    public static final long MAX_BYTES = 10L * 1024 * 1024;

    private static final Set<String> ALLOWED_EXTENSIONS = Set.of(
            "doc", "docx", "pdf", "txt", "md", "rtf", "odt",
            "xls", "xlsx", "csv", "ppt", "pptx",
            "zip", "rar", "7z",
            "png", "jpg", "jpeg", "gif");

    private static final String SUPPORTED_HINT =
            "doc / docx / pdf / txt / md / xls(x) / ppt(x) / zip / rar / 7z / 图片";

    private static final DateTimeFormatter DAY = DateTimeFormatter.ofPattern("yyyyMMdd");

    private static volatile Path root = Path.of("").toAbsolutePath();
    private static volatile Path baseDir = Path.of("data", "attachments").toAbsolutePath();

    /** 保存结果：数据库存的相对路径、原始文件名、字节数。 */
    public record StoredFile(String path, String name, long size) {
    }

    private FileStore() {
    }

    /** 由应用启动流程调用，指定应用根目录；附件统一落在 {@code <root>/data/attachments}。 */
    public static void init(Path applicationRoot) {
        root = applicationRoot.toAbsolutePath().normalize();
        baseDir = root.resolve("data").resolve("attachments");
    }

    public static Path baseDir() {
        return baseDir;
    }

    /** 校验附件是否可接收；不合法时抛出可直接展示给用户的提示。 */
    public static void validate(Path source) {
        if (source == null) {
            return;
        }
        if (!Files.isRegularFile(source)) {
            throw new ValidationException("附件不存在或不是文件：" + source);
        }
        long size;
        try {
            size = Files.size(source);
        } catch (IOException ex) {
            throw new DataAccessException("读取附件失败：" + ex.getMessage(), ex);
        }
        if (size == 0) {
            throw new ValidationException("附件是空文件，请重新选择");
        }
        if (size > MAX_BYTES) {
            throw new ValidationException("附件不能超过 " + humanSize(MAX_BYTES)
                    + "，当前为 " + humanSize(size));
        }
        String extension = extension(source);
        if (!ALLOWED_EXTENSIONS.contains(extension)) {
            throw new ValidationException("不支持的附件类型：" + (extension.isEmpty() ? "无扩展名" : extension)
                    + "。支持 " + SUPPORTED_HINT);
        }
    }

    /** 把外部文件复制进附件目录，返回数据库要保存的相对路径。 */
    public static StoredFile save(Path source, String category) {
        validate(source);
        try {
            Path directory = baseDir.resolve(category);
            Files.createDirectories(directory);
            String extension = extension(source);
            String stored = DAY.format(LocalDate.now()) + "-"
                    + UUID.randomUUID().toString().substring(0, 8)
                    + (extension.isEmpty() ? "" : "." + extension);
            Path target = directory.resolve(stored);
            Files.copy(source, target, StandardCopyOption.REPLACE_EXISTING);
            return new StoredFile(relative(target), source.getFileName().toString(), Files.size(target));
        } catch (IOException ex) {
            throw new DataAccessException("保存附件失败：" + ex.getMessage(), ex);
        }
    }

    /** 相对路径 → 绝对路径；数据库里可能存放历史绝对路径，两种都支持。 */
    public static Path resolve(String storedPath) {
        if (storedPath == null || storedPath.isBlank()) {
            return null;
        }
        Path path = Path.of(storedPath);
        return path.isAbsolute() ? path.normalize() : root.resolve(path).normalize();
    }

    /** 删除附件文件；失败只记日志，不让「删文件」拖垮业务。 */
    public static void deleteQuietly(String storedPath) {
        Path path = resolve(storedPath);
        if (path == null) {
            return;
        }
        try {
            Files.deleteIfExists(path);
        } catch (IOException ex) {
            AppLogger.get().warn("删除附件失败：" + path + "，" + ex.getMessage());
        }
    }

    /** 用系统默认程序打开附件。 */
    public static void open(String storedPath) {
        Path path = resolve(storedPath);
        if (path == null || !Files.isRegularFile(path)) {
            throw new ValidationException("附件不存在，可能已被移动或删除：" + path);
        }
        if (!Desktop.isDesktopSupported() || !Desktop.getDesktop().isSupported(Desktop.Action.OPEN)) {
            throw new ValidationException("当前系统不支持自动打开文件，请手动打开：" + path);
        }
        try {
            Desktop.getDesktop().open(path.toFile());
        } catch (IOException | UnsupportedOperationException ex) {
            throw new DataAccessException("打开附件失败：" + ex.getMessage() + "\n文件位置：" + path, ex);
        }
    }

    /** 展示用文件名：优先原始名，缺失时退回落盘文件名。 */
    public static String displayName(String storedPath, String originalName) {
        if (originalName != null && !originalName.isBlank()) {
            return originalName;
        }
        Path path = resolve(storedPath);
        return path == null ? "附件" : path.getFileName().toString();
    }

    public static String humanSize(long bytes) {
        if (bytes < 1024) {
            return bytes + " B";
        }
        if (bytes < 1024 * 1024) {
            return String.format(Locale.ROOT, "%.1f KB", bytes / 1024.0);
        }
        return String.format(Locale.ROOT, "%.1f MB", bytes / (1024.0 * 1024));
    }

    private static String relative(Path target) {
        Path normalized = target.toAbsolutePath().normalize();
        if (normalized.startsWith(root)) {
            return root.relativize(normalized).toString();
        }
        return normalized.toString();
    }

    private static String extension(Path source) {
        String name = source.getFileName() == null ? "" : source.getFileName().toString();
        int dot = name.lastIndexOf('.');
        return dot < 0 ? "" : name.substring(dot + 1).toLowerCase(Locale.ROOT);
    }
}
