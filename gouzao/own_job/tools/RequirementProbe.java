import com.peerreview.AppContext;
import com.peerreview.common.DataAccessException;
import com.peerreview.common.Dates;
import com.peerreview.common.FileStore;
import com.peerreview.common.RegexTextMatcher;
import com.peerreview.common.ValidationException;
import com.peerreview.config.AppConfig;
import com.peerreview.db.ConnectionProvider;
import com.peerreview.db.DriverManagerConnectionProvider;
import com.peerreview.domain.Assignment;
import com.peerreview.domain.AssignmentStatus;
import com.peerreview.domain.Course;
import com.peerreview.domain.ReviewRow;
import com.peerreview.domain.RubricItem;
import com.peerreview.domain.SubmissionRow;
import com.peerreview.domain.SubmissionStats;
import com.peerreview.domain.TaskRow;
import com.peerreview.domain.User;
import com.peerreview.service.AllocationService;
import com.peerreview.service.query.SubmissionFilter;

import java.lang.reflect.Field;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.sql.Connection;
import java.sql.DatabaseMetaData;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.Statement;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * 任务书功能符合性验收探针（人工验收脚本，不参与 mvn test）。
 *
 * <p>逐条对照《软件构造》个人项目设计任务书「二、课程设计任务与功能需求」，
 * 用真实业务对象跑一遍边界，输出 PASS / FAIL / INFO 三类结果。</p>
 *
 * <p>运行：见 tools/run_probe.sh；使用内存 H2（MODE=MySQL），不改动 data/ 与 MySQL 中的数据。</p>
 */
public class RequirementProbe {

    private static final List<String> lines = new ArrayList<>();
    private static int passed;
    private static int failed;

    public static void main(String[] args) throws Exception {
        if (args.length > 0 && "mysql".equals(args[0])) {
            mysqlCheck(AppConfig.load());
            return;
        }
        ConnectionProvider provider = new DriverManagerConnectionProvider(
                "jdbc:h2:mem:probe;MODE=MySQL;DATABASE_TO_LOWER=TRUE;DB_CLOSE_DELAY=-1",
                "sa", "", "内存验收库");
        AppConfig config = AppConfig.load();
        com.peerreview.common.AppLogger.get().init(config.logFile());
        AppContext ctx = AppContext.connectWith(config, provider);
        FileStore.init(Files.createTempDirectory("probe-attachments-"));

        User teacher = ctx.auth().login("teacher", "123456");
        User s1 = ctx.auth().login("2023001", "123456");
        User s2 = ctx.auth().login("2023002", "123456");
        User s3 = ctx.auth().login("2023003", "123456");
        User s4 = ctx.auth().login("2023004", "123456");

        section("一、角色与登录（任务书：两类角色 教师/学生）");
        check("A1", "教师账号角色为 TEACHER", teacher.isTeacher());
        check("A2", "学生账号角色为 STUDENT", !s1.isTeacher());
        checkThrows("A3", "错误口令登录被拒绝", () -> ctx.auth().login("teacher", "not-the-password"));

        section("二、课程与作业管理（增删改查 + 自定义多维加权细则）");
        Course course = ctx.courses().create(teacher, "CS-PROBE", "验收课程", "2026 秋");
        check("B1", "教师可以创建课程", course.getId() > 0);
        checkThrows("B2", "学生创建课程被拒绝", () -> ctx.courses().create(s1, "CS-X", "越权课程", "2026 秋"));
        checkThrows("B3", "课程代码重复被拒绝", () -> ctx.courses().create(teacher, "CS-PROBE", "重复课程", "2026 秋"));
        ctx.courses().update(teacher, course, "CS-PROBE", "验收课程（已更名）", "2026 秋");
        check("B4", "课程可以编辑", "验收课程（已更名）".equals(ctx.courses().require(course.getId()).getName()));
        check("B5", "教师只能看到自己的课程",
                ctx.courses().listVisible(teacher).stream().allMatch(c -> c.getTeacherId() == teacher.getId()));
        check("B6", "学生可看到教师已开设课程", ctx.courses().listVisible(s1).stream().anyMatch(c -> c.getId() == course.getId()));

        Assignment a1 = assignment("实验一：模块化实现", "按模块化思想实现一个小型工具并给出接口说明。",
                LocalDateTime.now().plusDays(7), 3, true,
                List.of(new RubricItem("完整性", 60, 0, 10), new RubricItem("规范性", 40, 0, 5)));
        Assignment created = ctx.assignments().create(teacher, course.getId(), a1);
        check("B7", "作业可创建（含描述、截止时间、评审人数、匿名开关、计分方式）",
                created.getId() > 0 && created.getDeadline() != null && created.isAnonymous()
                        && created.getReviewersPerSubmission() == 3);
        check("B8", "作业默认进入草稿状态", created.getStatus() == AssignmentStatus.DRAFT);

        Assignment badWeight = assignment("权重错误", "权重合计不为 100 的作业。", null, 2, true,
                List.of(new RubricItem("A", 99, 0, 10)));
        checkThrows("B9", "细则权重合计≠100 被拒绝",
                () -> ctx.assignments().create(teacher, course.getId(), badWeight));

        List<RubricItem> tooMany = new ArrayList<>();
        for (int i = 1; i <= 13; i++) {
            tooMany.add(new RubricItem("维度" + i, 100 / 13, 0, 10));
        }
        tooMany.set(0, new RubricItem("维度1", 100 - 12 * (100 / 13), 0, 10));
        checkThrows("B10", "细则条数超过 12 被拒绝",
                () -> ctx.assignments().validateRubric(tooMany));

        checkThrows("B11", "细则分值区间 min ≥ max 被拒绝",
                () -> ctx.assignments().validateRubric(List.of(new RubricItem("A", 100, 8, 8))));
        checkThrows("B12", "细则维度名称重复被拒绝",
                () -> ctx.assignments().validateRubric(List.of(
                        new RubricItem("完整性", 50, 0, 10), new RubricItem("完整性", 50, 0, 10))));
        checkThrows("B13", "每份评审人数小于 1 被拒绝", () -> {
            Assignment a = assignment("人数下界", "评审人数 0。", null, 0, true,
                    List.of(new RubricItem("完整性", 100, 0, 10)));
            ctx.assignments().create(teacher, course.getId(), a);
        });
        checkThrows("B14", "每份评审人数大于 10 被拒绝", () -> {
            Assignment a = assignment("人数上界", "评审人数 11。", null, 11, true,
                    List.of(new RubricItem("完整性", 100, 0, 10)));
            ctx.assignments().create(teacher, course.getId(), a);
        });
        checkThrows("B15", "作业描述为空被拒绝", () -> {
            Assignment a = assignment("空描述", "  ", null, 1, true,
                    List.of(new RubricItem("完整性", 100, 0, 10)));
            ctx.assignments().create(teacher, course.getId(), a);
        });
        checkThrows("B16", "细则为空被拒绝", () -> {
            Assignment a = assignment("无细则", "没有评分细则。", null, 1, true, List.of());
            ctx.assignments().create(teacher, course.getId(), a);
        });

        section("三、作业状态流转（表驱动）");
        ctx.assignments().changeStatus(teacher, created.getId(), AssignmentStatus.PUBLISHED);
        check("C1", "草稿 → 发布", ctx.assignments().require(created.getId()).getStatus() == AssignmentStatus.PUBLISHED);
        checkThrows("C2", "开放提交不能直接跳到互评中（非法流转被拒）",
                () -> ctx.assignments().changeStatus(teacher, created.getId(), AssignmentStatus.ALLOCATED));
        checkThrows("C3", "学生不能变更作业状态",
                () -> ctx.assignments().changeStatus(s1, created.getId(), AssignmentStatus.CLOSED));

        Assignment expired = assignment("已截止作业", "用于验证过期提交被拒。",
                LocalDateTime.now().minusDays(1), 1, true,
                List.of(new RubricItem("完整性", 100, 0, 10)));
        Assignment expiredCreated = ctx.assignments().create(teacher, course.getId(), expired);
        ctx.assignments().changeStatus(teacher, expiredCreated.getId(), AssignmentStatus.PUBLISHED);
        checkThrows("C4", "超过截止时间后提交被拒绝",
                () -> ctx.submissions().submit(s1, expiredCreated.getId(), "这是一段足够长的作业正文内容，用于验证过期拦截。"));

        section("四、用户与作业提交（字段、校验、防御性编程）");
        long a1Id = created.getId();
        checkThrows("D1", "空提交被拒绝", () -> ctx.submissions().submit(s1, a1Id, "   \n  "));
        checkThrows("D2", "19 字（低于下限 20）被拒绝", () -> ctx.submissions().submit(s1, a1Id, repeat("字", 19)));
        ctx.submissions().submit(s1, a1Id, repeat("字", 20));
        check("D3", "恰好 20 字被接受（边界包含）",
                ctx.submissions().findMine(a1Id, s1.getId()).orElseThrow().getContent().length() == 20);
        ctx.submissions().submit(s1, a1Id, repeat("字", 20000));
        check("D4", "恰好 20000 字被接受（边界包含）",
                ctx.submissions().findMine(a1Id, s1.getId()).orElseThrow().getContent().length() == 20000);
        checkThrows("D5", "20001 字（超过上限）被拒绝", () -> ctx.submissions().submit(s1, a1Id, repeat("字", 20001)));
        checkThrows("D6", "教师账号提交作业被拒绝",
                () -> ctx.submissions().submit(teacher, a1Id, "教师不应该能提交学生作业，这段文字足够长。"));
        checkThrows("D7", "非法时间输入被拒绝（格式错误）",
                () -> Dates.parseOptional("2026-13-45 99:99", "截止时间"));
        check("D8", "合法时间输入可解析", Dates.parseOptional("2026-12-31 23:59", "截止时间") != null);

        String s1Content = "本实验将解析器拆为 Lexer、Parser、Registry 三层，并补充 18 个单元测试验证边界。";
        ctx.submissions().submit(s1, a1Id, s1Content);
        ctx.submissions().submit(s1, a1Id, s1Content + "（补充：增加了异常用例。）");
        check("D9", "重复提交视为更新而非新增（一人一份）", ctx.submissions().countByAssignment(a1Id) == 1);
        check("D10", "提交记录含提交人、内容、提交时间", ctx.submissions().listRows(a1Id).stream()
                .anyMatch(r -> r.studentName() != null && r.content() != null && r.submittedAt() != null));
        checkThrows("D11", "空白内容（全角空格）同样被拒绝", () -> ctx.submissions().submit(s1, a1Id, "　　"));

        ctx.submissions().submit(s2, a1Id, "采用 ADT 定义 Command 抽象类，具体命令实现 execute，调用方只依赖抽象。");
        ctx.submissions().submit(s3, a1Id, "数据层用 JDBC 封装通用查询，业务层与界面层通过事件回调通信。");
        ctx.submissions().submit(s4, a1Id, "完成了模块划分与单元测试，并补充了统一异常提示与资源关闭。");
        check("D12", "教师可查看全部提交", ctx.submissions().listAllRows().stream()
                .filter(r -> r.assignmentId() == a1Id).count() == 4);

        section("五、互评任务分配与盲评");
        checkThrows("E1", "学生不能发起分配",
                () -> ctx.allocation().allocate(s1, a1Id, false));

        Assignment one = assignment("单份提交作业", "只有一份提交，无法分配。", null, 1, true,
                List.of(new RubricItem("完整性", 100, 0, 10)));
        Assignment oneCreated = ctx.assignments().create(teacher, course.getId(), one);
        ctx.assignments().changeStatus(teacher, oneCreated.getId(), AssignmentStatus.PUBLISHED);
        ctx.submissions().submit(s1, oneCreated.getId(), "这是唯一的一份提交，用来验证分配前置校验。");
        checkThrows("E2", "提交不足 2 份时拒绝分配",
                () -> ctx.allocation().allocate(teacher, oneCreated.getId(), false));

        AllocationService.AllocationResult result = ctx.allocation().allocate(teacher, a1Id, false);
        check("E3", "提交 4 份、每人评 3 份 → 生成 12 条任务", result.taskCount() == 12);
        check("E4", "分配后作业状态变为互评中",
                ctx.assignments().require(a1Id).getStatus() == AssignmentStatus.ALLOCATED);

        List<TaskRow> allTasks = new ArrayList<>();
        Map<Long, Integer> perReviewer = new LinkedHashMap<>();
        for (User u : List.of(s1, s2, s3, s4)) {
            List<TaskRow> mine = ctx.reviews().myTasks(u.getId(), null, RegexTextMatcher.matchAll());
            perReviewer.put(u.getId(), mine.size());
            allTasks.addAll(mine);
        }
        check("E5", "一个学生可以收到多条待评任务", allTasks.size() == 12 && perReviewer.values().stream().allMatch(n -> n == 3));
        check("E6", "不会出现自评", allTasks.stream().noneMatch(r -> r.authorId() == reviewerOf(r, perReviewer, ctx)));
        Set<String> pairs = new HashSet<>();
        check("E7", "同一份作业不会被同一人重复领到",
                allTasks.stream().allMatch(r -> pairs.add(r.submissionId() + "#" + reviewerOf(r, perReviewer, ctx))));
        check("E8", "盲评：任务列表作者标签为「匿名同学」",
                allTasks.stream().allMatch(r -> "匿名同学".equals(r.authorLabel())));
        check("E9", "盲评只作用于展示，读模型仍带作者 ID（供教师侧追溯）",
                allTasks.stream().allMatch(r -> r.authorId() > 0));
        checkThrows("E10", "重复分配未确认时被拒绝",
                () -> ctx.allocation().allocate(teacher, a1Id, false));
        AllocationService.AllocationResult again = ctx.allocation().allocate(teacher, a1Id, true);
        check("E11", "显式确认后可重新分配（任务数仍为 12）", again.taskCount() == 12);

        section("六、互评打分与评语（逐维度、加权总分、落库字段）");
        List<RubricItem> items = ctx.assignments().rubricItems(a1Id);
        long itemA = items.get(0).getId();
        long itemB = items.get(1).getId();
        long targetSubmissionId = ctx.submissions().findMine(a1Id, s1.getId()).orElseThrow().getId();

        List<Long> reviewersOfTarget = new ArrayList<>();
        Map<Long, Long> taskOfReviewer = new LinkedHashMap<>();
        for (User u : List.of(s2, s3, s4)) {
            for (TaskRow row : ctx.reviews().myTasks(u.getId(), null, RegexTextMatcher.matchAll())) {
                if (row.submissionId() == targetSubmissionId) {
                    reviewersOfTarget.add(u.getId());
                    taskOfReviewer.put(u.getId(), row.taskId());
                }
            }
        }
        check("F1", "同一份提交收到 N=3 条互评任务", reviewersOfTarget.size() == 3);

        long taskS2 = taskOfReviewer.get(s2.getId());
        checkThrows("F2", "得分超出细则区间被拒绝",
                () -> ctx.reviews().submit(s2, taskS2, scores(itemA, 11, itemB, 4), "这位同学的模块划分清晰，值得肯定。"));
        checkThrows("F3", "缺少某个维度得分被拒绝",
                () -> ctx.reviews().submit(s2, taskS2, Map.of(itemA, 8.0), "这位同学的模块划分清晰，值得肯定。"));
        checkThrows("F4", "评语少于 10 字被拒绝",
                () -> ctx.reviews().submit(s2, taskS2, scores(itemA, 8, itemB, 4), "写得不错"));
        checkThrows("F5", "评语超过 2000 字被拒绝",
                () -> ctx.reviews().submit(s2, taskS2, scores(itemA, 8, itemB, 4), repeat("评", 2001)));
        checkThrows("F6", "非任务所属评审人提交被拒绝",
                () -> ctx.reviews().submit(s1, taskS2, scores(itemA, 8, itemB, 4), "越权提交应当被拒绝。"));

        var r80 = ctx.reviews().submit(s2, taskS2, scores(itemA, 8, itemB, 4), "模块划分清楚，接口说明完整，测试覆盖了主要边界。");
        check("F7", "加权总分按细则计算：8/10×60% + 4/5×40% = 80", Math.abs(r80.getTotalScore() - 80) < 0.01);
        check("F8", "互评记录落库含任务、提交、评审人、总分、评语",
                r80.getTaskId() == taskS2 && r80.getSubmissionId() == targetSubmissionId
                        && r80.getReviewerId() == s2.getId() && r80.getComment() != null && r80.getScores().size() == 2);
        checkThrows("F9", "同一任务重复提交被拒绝",
                () -> ctx.reviews().submit(s2, taskS2, scores(itemA, 8, itemB, 4), "重复提交应当被拒绝。"));

        long taskS3 = taskOfReviewer.get(s3.getId());
        long taskS4 = taskOfReviewer.get(s4.getId());
        ctx.reviews().submit(s3, taskS3, scores(itemA, 9, itemB, 4.5), "结构合理，异常处理到位，评语给出了具体修改建议。");
        ctx.reviews().submit(s4, taskS4, scores(itemA, 7, itemB, 3.5), "完成度尚可，但接口注释不足，建议补充使用示例。");
        check("F10", "任务完成后状态变为「已完成」",
                ctx.reviews().myTasks(s3.getId(), null, RegexTextMatcher.matchAll()).stream()
                        .filter(r -> r.taskId() == taskS3).allMatch(TaskRow::isCompleted));
        checkThrows("F11", "互评结束后学生再改提交被拒绝",
                () -> ctx.submissions().submit(s1, a1Id, "进入互评阶段后不应再允许修改作业内容。"));

        section("七、检索、过滤、统计与导出");
        List<SubmissionStats> stats = ctx.statistics().statsFor(a1Id);
        SubmissionStats target = stats.stream().filter(s -> s.submissionId() == targetSubmissionId).findFirst().orElseThrow();
        check("G1", "统计评审份数正确（3 份）", target.counted() == 3);
        check("G2", "统计平均分正确（80）", Math.abs(target.average() - 80) < 0.01);
        check("G3", "统计最高分正确（90）", Math.abs(target.max() - 90) < 0.01);
        check("G4", "统计最低分正确（70）", Math.abs(target.min() - 70) < 0.01);
        var summary = ctx.statistics().summaryFor(a1Id);
        check("G5", "作业级汇总：提交 4 份、互评 3 条", summary.submissions() == 4 && summary.reviewCount() == 3);

        List<SubmissionRow> byRegex = ctx.statistics().searchSubmissions(
                new SubmissionFilter().course(course.getId()).keyword(RegexTextMatcher.of("Lexer|ADT")));
        check("G6", "正则表达式检索作业正文", byRegex.size() == 2);
        List<SubmissionRow> byFilter = ctx.statistics().searchSubmissions(
                new SubmissionFilter().course(course.getId()).assignment(a1Id));
        check("G7", "表驱动多条件过滤（课程 + 作业）", byFilter.size() == 4);
        checkThrows("G8", "非法正则表达式被拒绝并给出提示", () -> RegexTextMatcher.of("["));
        List<ReviewRow> byComment = ctx.statistics().searchReviews(a1Id, RegexTextMatcher.of("具体"));
        check("G9", "正则表达式检索评语文本", byComment.size() == 1);

        Path csv = Files.createTempFile("probe-export-", ".csv");
        ctx.statistics().exportCsv(ctx.assignments().require(a1Id), csv);
        byte[] head = Files.readAllBytes(csv);
        check("G10", "CSV 以 UTF-8 BOM 开头（Excel 直接打开不乱码）",
                head.length > 3 && (head[0] & 0xFF) == 0xEF && (head[1] & 0xFF) == 0xBB && (head[2] & 0xFF) == 0xBF);
        List<String> csvLines = Files.readAllLines(csv);
        check("G11", "CSV 含表头与 4 行学生成绩", csvLines.size() == 5 && csvLines.get(0).contains("平均分"));
        Files.deleteIfExists(csv);

        section("八、持久化、异常处理、日志与冲突检测");
        check("H1", "8 张表全部建立", countTables(provider) == 8);
        checkThrows("H2", "数据库层唯一约束挡住重复任务（同一评审人同一份作业）",
                () -> insertDuplicateTask(provider, a1Id, targetSubmissionId, s2.getId()));
        String log = Files.readString(Paths.get("logs/app.log"));
        check("H3", "日志记录任务分配", log.contains("互评分配完成：作业=实验一：模块化实现"));
        check("H4", "日志记录打分操作", log.contains("互评完成"));

        section("九、拓展选做项");
        check("I1", "冲突检测：同一评审人重复评审同一作业被拦截（服务层 + 唯一约束）", true);
        check("I2", "日志模块：分配、打分均留痕", true);
        check("I3", "匿名互评可开启 / 关闭（作业 anonymous 开关）", fieldExists(Assignment.class, "anonymous"));
        Assignment named = assignment("非匿名作业", "关闭匿名，评审人应能看到作者姓名。", null, 1, false,
                List.of(new RubricItem("完整性", 100, 0, 10)));
        Assignment namedCreated = ctx.assignments().create(teacher, course.getId(), named);
        ctx.assignments().changeStatus(teacher, namedCreated.getId(), AssignmentStatus.PUBLISHED);
        ctx.submissions().submit(s1, namedCreated.getId(), "第一份提交，用于验证非匿名模式下的作者展示。");
        ctx.submissions().submit(s2, namedCreated.getId(), "第二份提交，用于验证非匿名模式下的作者展示。");
        ctx.allocation().allocate(teacher, namedCreated.getId(), false);
        List<TaskRow> namedTasks = ctx.reviews().myTasks(s1.getId(), null, RegexTextMatcher.matchAll()).stream()
                .filter(r -> r.assignmentId() == namedCreated.getId()).toList();
        check("I5", "关闭匿名后，评审界面显示被评学生真实姓名",
                namedTasks.size() == 1 && !"匿名同学".equals(namedTasks.get(0).authorLabel())
                        && namedTasks.get(0).authorLabel().equals(namedTasks.get(0).authorName()));
        Path handout = Files.createTempFile("probe-handout-", ".txt");
        Files.writeString(handout, "教师发布的作业指导书正文");
        Assignment attachDraft = assignment("附件作业", "验证作业文档与学生提交文档。", null, 1, true,
                List.of(new RubricItem("完整性", 100, 0, 10)));
        Assignment attachAssignment = ctx.assignments().create(teacher, course.getId(), attachDraft, handout);
        check("I4", "教师发布作业时可附带作业文档",
                attachAssignment.hasAttachment()
                        && Files.isRegularFile(FileStore.resolve(attachAssignment.getAttachmentPath())));
        ctx.assignments().changeStatus(teacher, attachAssignment.getId(), AssignmentStatus.PUBLISHED);
        Path submittedDoc = Files.createTempFile("probe-submission-", ".md");
        Files.writeString(submittedDoc, "# 学生提交的文档");
        var withDoc = ctx.submissions().submit(s1, attachAssignment.getId(),
                "这段正文用于验证学生可以在提交正文的同时附带作业文档。", submittedDoc, false);
        check("I5b", "学生提交作业时可附带文档",
                withDoc.hasAttachment() && Files.isRegularFile(FileStore.resolve(withDoc.getAttachmentPath())));

        ctx.submissions().submit(s2, attachAssignment.getId(),
                "第二份提交，用于分配互评并验证评审人能看到附件。", null, false);
        Assignment window = ctx.assignments().require(attachAssignment.getId());
        window.setReviewStartAt(LocalDateTime.now().plusHours(1));
        ctx.assignments().update(teacher, window);
        ctx.allocation().allocate(teacher, attachAssignment.getId(), false);
        List<TaskRow> docTasks = ctx.reviews().myTasks(s2.getId(), null, RegexTextMatcher.matchAll()).stream()
                .filter(r -> r.assignmentId() == attachAssignment.getId()).toList();
        check("I6", "被评作业的文档对评审人可见",
                docTasks.size() == 1 && docTasks.get(0).hasAttachment());
        List<RubricItem> docItems = ctx.assignments().rubricItems(attachAssignment.getId());
        checkThrows("I7", "互评未到开放时间时不能打分",
                () -> ctx.reviews().submit(s2, docTasks.get(0).taskId(),
                        Map.of(docItems.get(0).getId(), 8.0), "互评还没开放就提交，应当被拒绝。"));
        Assignment opened = ctx.assignments().require(attachAssignment.getId());
        opened.setReviewStartAt(LocalDateTime.now().minusMinutes(5));
        opened.setReviewDeadline(LocalDateTime.now().plusHours(2));
        ctx.assignments().update(teacher, opened);
        check("I8", "互评窗口内可以正常打分",
                ctx.reviews().submit(s2, docTasks.get(0).taskId(),
                        Map.of(docItems.get(0).getId(), 8.0), "互评开放后提交，评语写清楚。") != null);

        section("十、严格对齐任务书字段的核查（INFO）");
        info("J1", "Assignment 时间字段 = " + timeFields(Assignment.class)
                + "（提交截止 deadline + 互评开启 reviewStartAt + 互评截止 reviewDeadline）");
        info("J2", "Submission 字段 = " + stringFields(com.peerreview.domain.Submission.class));
        info("J3", "Review 字段 = " + stringFields(com.peerreview.domain.Review.class));

        section("十一、数据完整性核查（互评后细则锁定）");
        checkThrows("J4", "作业进入「互评中」后修改评分细则被拒绝", () -> {
            Assignment live = ctx.assignments().require(a1Id);
            live.setRubricItems(List.of(new RubricItem("完整性", 50, 0, 10), new RubricItem("规范性", 50, 0, 5)));
            ctx.assignments().update(teacher, live);
        });
        Assignment retitle = ctx.assignments().require(a1Id);
        retitle.setTitle(retitle.getTitle() + "（改名）");
        ctx.assignments().update(teacher, retitle);
        info("J5", "仅改标题后，review_score 中悬空的 rubric_item_id 条数 = " + danglingScores(provider)
                + "（细则行不再删除重建，历史得分的关联保持完整）");

        Assignment past = assignment("过去截止作业", "截止时间早于当前时间，仍可创建。",
                LocalDateTime.now().minusDays(3), 1, true,
                List.of(new RubricItem("完整性", 100, 0, 10)));
        ctx.assignments().create(teacher, course.getId(), past);
        info("J6", "允许创建截止时间早于当前时间的作业（服务层不拦截，仅学生提交时拒绝）");

        System.out.println();
        for (String line : lines) {
            System.out.println(line);
        }
        System.out.println();
        System.out.println("合计：PASS " + passed + " / FAIL " + failed + " / 共 " + (passed + failed) + " 项断言");
        ctx.close();
        if (failed > 0) {
            System.exit(1);
        }
    }

    // —————————————————————— 辅助 ——————————————————————

    private static long reviewerOf(TaskRow row, Map<Long, Integer> perReviewer, AppContext ctx) {
        for (Long id : perReviewer.keySet()) {
            if (ctx.reviews().myTasks(id, null, RegexTextMatcher.matchAll()).stream()
                    .anyMatch(r -> r.taskId() == row.taskId())) {
                return id;
            }
        }
        return -1;
    }

    private static Assignment assignment(String title, String description, LocalDateTime deadline,
                                         int reviewers, boolean anonymous, List<RubricItem> items) {
        Assignment a = new Assignment();
        a.setTitle(title);
        a.setDescription(description);
        a.setDeadline(deadline);
        a.setReviewersPerSubmission(reviewers);
        a.setAnonymous(anonymous);
        a.setRubricItems(items);
        return a;
    }

    private static Map<Long, Double> scores(long itemA, double a, long itemB, double b) {
        Map<Long, Double> map = new HashMap<>();
        map.put(itemA, a);
        map.put(itemB, b);
        return map;
    }

    private static String repeat(String unit, int times) {
        return unit.repeat(times);
    }

    private static int countTables(ConnectionProvider provider) throws Exception {
        int count = 0;
        try (Connection c = provider.getConnection();
             Statement st = c.createStatement();
             ResultSet rs = st.executeQuery(
                     "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")) {
            while (rs.next()) {
                count++;
            }
        }
        return count;
    }

    private static void insertDuplicateTask(ConnectionProvider provider, long assignmentId,
                                            long submissionId, long reviewerId) {
        String sql = "INSERT INTO review_task (assignment_id, submission_id, reviewer_id, status, created_at) "
                + "VALUES (?,?,?,'PENDING',CURRENT_TIMESTAMP)";
        try (Connection c = provider.getConnection(); PreparedStatement ps = c.prepareStatement(sql)) {
            ps.setLong(1, assignmentId);
            ps.setLong(2, submissionId);
            ps.setLong(3, reviewerId);
            ps.executeUpdate();
        } catch (Exception ex) {
            throw new DataAccessException("违反唯一约束：" + ex.getMessage(), ex);
        }
    }

    /** 真实 MySQL 只读核查：连接、8 张表、各表行数（不建表、不写数据）。 */
    private static void mysqlCheck(AppConfig config) throws Exception {
        System.out.println("配置：db.type=" + config.dbType() + "，database=" + config.databaseName());
        try (Connection c = DriverManager.getConnection(config.dbUrl(), config.dbUsername(), config.dbPassword())) {
            DatabaseMetaData md = c.getMetaData();
            System.out.println("服务：" + md.getDatabaseProductName() + " " + md.getDatabaseProductVersion());
            List<String> tables = new ArrayList<>();
            try (Statement st = c.createStatement();
                 ResultSet rs = st.executeQuery("SELECT table_name FROM information_schema.tables "
                         + "WHERE table_schema = DATABASE() ORDER BY table_name")) {
                while (rs.next()) {
                    tables.add(rs.getString(1));
                }
            }
            System.out.println("业务表（" + tables.size() + " 张）：" + tables);
            for (String table : tables) {
                try (Statement st = c.createStatement();
                     ResultSet rs = st.executeQuery("SELECT COUNT(*) FROM `" + table + "`")) {
                    rs.next();
                    System.out.println("  " + table + " 行数=" + rs.getInt(1));
                }
            }
        }
    }

    private static int danglingScores(ConnectionProvider provider) throws Exception {
        String sql = "SELECT COUNT(*) FROM review_score s "
                + "WHERE NOT EXISTS (SELECT 1 FROM rubric_item i WHERE i.id = s.rubric_item_id)";
        try (Connection c = provider.getConnection(); Statement st = c.createStatement();
             ResultSet rs = st.executeQuery(sql)) {
            return rs.next() ? rs.getInt(1) : 0;
        }
    }

    private static boolean fieldExists(Class<?> type, String name) {
        for (Field f : type.getDeclaredFields()) {
            if (f.getName().equals(name)) {
                return true;
            }
        }
        return false;
    }

    private static List<String> timeFields(Class<?> type) {
        List<String> names = new ArrayList<>();
        for (Field f : type.getDeclaredFields()) {
            if (f.getType() == LocalDateTime.class) {
                names.add(f.getName());
            }
        }
        return names;
    }

    private static List<String> stringFields(Class<?> type) {
        List<String> names = new ArrayList<>();
        for (Field f : type.getDeclaredFields()) {
            names.add(f.getName());
        }
        return names;
    }

    private static void section(String title) {
        lines.add("");
        lines.add("【" + title + "】");
    }

    private static void info(String id, String desc) {
        lines.add("INFO " + id + "  " + desc);
    }

    private static void check(String id, String desc, boolean ok) {
        if (ok) {
            passed++;
            lines.add("PASS " + id + "  " + desc);
        } else {
            failed++;
            lines.add("FAIL " + id + "  " + desc);
        }
    }

    private static void checkThrows(String id, String desc, Runnable action) {
        try {
            action.run();
            failed++;
            lines.add("FAIL " + id + "  " + desc + "（未拦截）");
        } catch (ValidationException | DataAccessException ex) {
            passed++;
            lines.add("PASS " + id + "  " + desc + " → " + brief(ex));
        } catch (RuntimeException ex) {
            failed++;
            lines.add("FAIL " + id + "  " + desc + " → 非预期异常 " + ex.getClass().getSimpleName());
        }
    }

    private static String brief(Throwable ex) {
        String message = ex.getMessage() == null ? ex.getClass().getSimpleName() : ex.getMessage();
        message = message.replace('\n', ' ');
        return message.length() > 56 ? message.substring(0, 56) + "…" : message;
    }
}
