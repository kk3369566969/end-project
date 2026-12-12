package cn.edu.ir.se.util;

import java.time.LocalTime;
import java.time.format.DateTimeFormatter;

/** 极简控制台日志，带时间戳与级别，便于观察抓取/建索引过程。 */
public final class Log {

    private static final DateTimeFormatter FMT = DateTimeFormatter.ofPattern("HH:mm:ss.SSS");

    private Log() {
    }

    public static void info(String fmt, Object... args) {
        print("INFO", fmt, args);
    }

    public static void warn(String fmt, Object... args) {
        print("WARN", fmt, args);
    }

    public static void error(String fmt, Object... args) {
        print("ERROR", fmt, args);
    }

    private static void print(String level, String fmt, Object... args) {
        String msg = (args == null || args.length == 0) ? fmt : String.format(fmt, args);
        System.out.printf("[%s] %-5s %s%n", LocalTime.now().format(FMT), level, msg);
    }
}
