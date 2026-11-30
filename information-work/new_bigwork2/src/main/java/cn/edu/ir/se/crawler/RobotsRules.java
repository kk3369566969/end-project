package cn.edu.ir.se.crawler;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * robots.txt 的简化实现：仅处理 User-agent 分组下的 Allow / Disallow 前缀规则，
 * 采用「最长匹配优先」判定，符合主流爬虫的基本约定。
 */
public final class RobotsRules {

    public static final RobotsRules ALLOW_ALL = new RobotsRules(List.of(), List.of());

    private final List<String> allow;
    private final List<String> disallow;

    private RobotsRules(List<String> allow, List<String> disallow) {
        this.allow = allow;
        this.disallow = disallow;
    }

    public static RobotsRules parse(String content, String agentName) {
        List<String> allow = new ArrayList<>();
        List<String> disallow = new ArrayList<>();
        if (content == null || content.isBlank()) {
            return ALLOW_ALL;
        }
        String agent = agentName.toLowerCase(Locale.ROOT);
        boolean groupMatches = false;
        boolean rulesStarted = false;

        for (String raw : content.split("\\R")) {
            String line = raw;
            int hash = line.indexOf('#');
            if (hash >= 0) {
                line = line.substring(0, hash);
            }
            line = line.trim();
            int colon = line.indexOf(':');
            if (colon < 0) {
                continue;
            }
            String key = line.substring(0, colon).trim().toLowerCase(Locale.ROOT);
            String value = line.substring(colon + 1).trim();

            switch (key) {
                case "user-agent" -> {
                    // 上一组已经出现规则，则该行开始一个新分组
                    if (rulesStarted) {
                        groupMatches = false;
                        rulesStarted = false;
                    }
                    String v = value.toLowerCase(Locale.ROOT);
                    if (v.equals("*") || (!v.isEmpty() && agent.contains(v))) {
                        groupMatches = true;
                    }
                }
                case "allow" -> {
                    rulesStarted = true;
                    if (groupMatches && !value.isEmpty()) {
                        allow.add(value);
                    }
                }
                case "disallow" -> {
                    rulesStarted = true;
                    if (groupMatches && !value.isEmpty()) {
                        disallow.add(value);
                    }
                }
                default -> {
                    // Sitemap / Crawl-delay 等指令本实验不处理
                }
            }
        }
        return new RobotsRules(allow, disallow);
    }

    public boolean allows(String path) {
        String p = (path == null || path.isEmpty()) ? "/" : path;
        int bestAllow = -1;
        for (String rule : allow) {
            if (p.startsWith(rule) && rule.length() > bestAllow) {
                bestAllow = rule.length();
            }
        }
        int bestDisallow = -1;
        for (String rule : disallow) {
            if (p.startsWith(rule) && rule.length() > bestDisallow) {
                bestDisallow = rule.length();
            }
        }
        if (bestDisallow < 0) {
            return true;
        }
        return bestAllow >= bestDisallow;
    }

    public int disallowCount() {
        return disallow.size();
    }
}
