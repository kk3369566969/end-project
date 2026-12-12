package com.peerreview.service;

import com.peerreview.AppContext;
import com.peerreview.common.FileStore;
import com.peerreview.common.RegexTextMatcher;
import com.peerreview.common.ValidationException;
import com.peerreview.config.AppConfig;
import com.peerreview.db.ConnectionProvider;
import com.peerreview.db.DriverManagerConnectionProvider;
import com.peerreview.domain.Assignment;
import com.peerreview.domain.AssignmentStatus;
import com.peerreview.domain.Course;
import com.peerreview.domain.RubricItem;
import com.peerreview.domain.Submission;
import com.peerreview.domain.TaskRow;
import com.peerreview.domain.User;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.MethodOrderer;
import org.junit.jupiter.api.Order;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestMethodOrder;
import org.junit.jupiter.api.io.TempDir;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * 附件与互评时段的验收测试。
 *
 * <p>覆盖任务书「拓展选做：学生提交作业时可提交文档、教师发布作业时也可发布文档」，
 * 以及「互评开启/截止时间」字段的两侧边界：未开放、已截止、细则锁定。</p>
 */
@DisplayName("附件与互评时段")
@TestMethodOrder(MethodOrderer.OrderAnnotation.class)
class AttachmentAndReviewWindowTest {

    @TempDir
    static Path workDir;

    private static AppContext context;
    private static ConnectionProvider provider;
    private static User teacher;
    private static User studentA;
    private static User studentB;
    private static Course course;
    private static long assignmentId;

    @BeforeAll
    static void setUp() {
        provider = new DriverManagerConnectionProvider(
                "jdbc:h2:mem:attachment;MODE=MySQL;DATABASE_TO_LOWER=TRUE;DB_CLOSE_DELAY=-1",
                "sa", "", "内存测试库");
        context = AppContext.connectWith(AppConfig.load(), provider);
        FileStore.init(workDir);
        teacher = context.auth().login("teacher", "123456");
        studentA = context.auth().login("2023001", "123456");
        studentB = context.auth().login("2023002", "123456");
        course = context.courses().create(teacher, "CS501", "软件构造实验", "2026 秋");
    }

    @AfterAll
    static void tearDown() {
        context.close();
    }

    @Test
    @Order(1)
    @DisplayName("教师发布作业时可附带文档，学生提交时可附带文档")
    void teacherAndStudentAttachments() throws IOException {
        Path handout = file("实验指导书.pdf", "评分标准与提交要求");
        Assignment draft = assignment("实验三：文档附件", 1,
                List.of(new RubricItem("完整性", 50, 0, 10), new RubricItem("规范性", 50, 0, 10)));
        Assignment created = context.assignments().create(teacher, course.getId(), draft, handout);
        assignmentId = created.getId();

        Assignment stored = context.assignments().require(assignmentId);
        assertTrue(stored.hasAttachment());
        assertEquals("实验指导书.pdf", stored.getAttachmentName());
        assertTrue(Files.isRegularFile(FileStore.resolve(stored.getAttachmentPath())));
    }

    @Test
    @Order(2)
    @DisplayName("提交附件：可保存、可替换、可移除，正文更新不会丢附件")
    void submissionAttachmentLifecycle() throws IOException {
        context.assignments().changeStatus(teacher, assignmentId, AssignmentStatus.PUBLISHED);
        Path first = file("初稿.txt", "第一版内容");
        Submission saved = context.submissions().submit(studentA, assignmentId, content(), first, false);
        assertTrue(saved.hasAttachment());
        assertEquals("初稿.txt", saved.getAttachmentName());
        Path firstStored = FileStore.resolve(saved.getAttachmentPath());
        assertTrue(Files.isRegularFile(firstStored));

        // 只改正文：附件必须保留
        Submission edited = context.submissions().submit(studentA, assignmentId, content() + "补充。", null, false);
        assertEquals("初稿.txt", edited.getAttachmentName());
        assertTrue(Files.isRegularFile(firstStored));

        // 替换：旧文件删除，新文件存在
        Path second = file("终稿.txt", "第二版内容");
        Submission replaced = context.submissions().submit(studentA, assignmentId, content(), second, false);
        assertEquals("终稿.txt", replaced.getAttachmentName());
        assertFalse(Files.exists(firstStored));
        Path secondStored = FileStore.resolve(replaced.getAttachmentPath());
        assertTrue(Files.isRegularFile(secondStored));

        // 移除：字段清空，文件删除
        Submission removed = context.submissions().submit(studentA, assignmentId, content(), null, true);
        assertFalse(removed.hasAttachment());
        assertFalse(Files.exists(secondStored));
    }

    @Test
    @Order(3)
    @DisplayName("非法附件被拦：类型不符、空文件、超过 10 MB")
    void invalidAttachmentsRejected() throws IOException {
        Path exe = file("setup.exe", "not a document");
        assertThrows(ValidationException.class,
                () -> context.submissions().submit(studentA, assignmentId, content(), exe, false));

        Path empty = file("empty.txt", "");
        assertThrows(ValidationException.class,
                () -> context.submissions().submit(studentA, assignmentId, content(), empty, false));

        Path huge = workDir.resolve("huge.zip");
        Files.write(huge, new byte[10 * 1024 * 1024 + 1]);
        assertThrows(ValidationException.class,
                () -> context.submissions().submit(studentA, assignmentId, content(), huge, false));
    }

    @Test
    @Order(4)
    @DisplayName("互评时段未到不能打分，进入窗口后可打分，超时后拒绝")
    void reviewWindowEnforced() throws IOException {
        // 再准备一份提交，才能分配互评
        context.submissions().submit(studentB, assignmentId, content() + "（B 的作业）", null, false);

        Assignment live = context.assignments().require(assignmentId);
        live.setReviewStartAt(LocalDateTime.now().plusHours(2));
        live.setReviewDeadline(LocalDateTime.now().plusHours(4));
        context.assignments().update(teacher, live);

        context.allocation().allocate(teacher, assignmentId, false);

        long taskId = firstTaskOf(studentA, assignmentId);
        Map<Long, Double> scores = scores(assignmentId, 8);
        assertThrows(ValidationException.class,
                () -> context.reviews().submit(studentA, taskId, scores, "互评还没开放就应被拒绝。"),
                "未到开放时间不能提交");

        // 把窗口调整为「现在可评」
        Assignment openNow = context.assignments().require(assignmentId);
        openNow.setReviewStartAt(LocalDateTime.now().minusMinutes(10));
        openNow.setReviewDeadline(LocalDateTime.now().plusMinutes(30));
        context.assignments().update(teacher, openNow);
        assertNotNull(context.reviews().submit(studentA, taskId, scores(assignmentId, 8),
                "互评开放后可以正常提交，评语写清楚。"));

        // 再改回「已截止」，另一条任务提交应被拒绝
        Assignment closed = context.assignments().require(assignmentId);
        closed.setReviewDeadline(LocalDateTime.now().minusMinutes(1));
        context.assignments().update(teacher, closed);
        long otherTask = firstTaskOf(studentB, assignmentId);
        assertThrows(ValidationException.class,
                () -> context.reviews().submit(studentB, otherTask, scores, "互评已截止就应被拒绝。"),
                "超过截止时间不能提交");
    }

    @Test
    @Order(5)
    @DisplayName("互评截止时间必须晚于开始时间")
    void reviewWindowOrderValidated() {
        Assignment draft = assignment("时间顺序校验", 1,
                List.of(new RubricItem("完整性", 100, 0, 10)));
        draft.setReviewStartAt(LocalDateTime.now().plusHours(5));
        draft.setReviewDeadline(LocalDateTime.now().plusHours(1));
        assertThrows(ValidationException.class,
                () -> context.assignments().create(teacher, course.getId(), draft));
    }

    @Test
    @Order(6)
    @DisplayName("互评开始后评分细则锁定：改维度被拒，改标题仍可保存")
    void rubricLockedAfterAllocation() {
        assertThrows(ValidationException.class, () -> {
            Assignment live = context.assignments().require(assignmentId);
            live.setRubricItems(List.of(new RubricItem("完整性", 60, 0, 10), new RubricItem("规范性", 40, 0, 10)));
            context.assignments().update(teacher, live);
        }, "已进入互评阶段不允许改细则");

        Assignment live = context.assignments().require(assignmentId);
        live.setTitle("实验三：文档附件（已改名）");
        context.assignments().update(teacher, live);
        assertEquals("实验三：文档附件（已改名）", context.assignments().require(assignmentId).getTitle());
    }

    @Test
    @Order(7)
    @DisplayName("教师可移除作业附件，旧文件随之删除")
    void teacherAttachmentRemoved() {
        Assignment live = context.assignments().require(assignmentId);
        String before = live.getAttachmentPath();
        assertNotNull(before);

        live.setTitle(live.getTitle());
        context.assignments().update(teacher, live, null, true);
        assertFalse(context.assignments().require(assignmentId).hasAttachment());
        assertFalse(Files.exists(FileStore.resolve(before)));
    }

    // ———————————————————— 辅助 ————————————————————

    private static Path file(String name, String text) throws IOException {
        Path path = workDir.resolve(name);
        Files.writeString(path, text, StandardCharsets.UTF_8);
        return path;
    }

    private static String content() {
        return "本实验按模块拆分实现，并补充了单元测试，覆盖正常、边界与异常三类情况。";
    }

    private static Assignment assignment(String title, int reviewers, List<RubricItem> items) {
        Assignment assignment = new Assignment();
        assignment.setTitle(title);
        assignment.setDescription("附件与互评时段验收用的作业说明。");
        assignment.setReviewersPerSubmission(reviewers);
        assignment.setAnonymous(true);
        assignment.setRubricItems(items);
        return assignment;
    }

    private static long firstTaskOf(User reviewer, long assignment) {
        return context.reviews().myTasks(reviewer.getId(), null, RegexTextMatcher.matchAll()).stream()
                .filter(row -> row.assignmentId() == assignment)
                .map(TaskRow::taskId)
                .findFirst()
                .orElseThrow();
    }

    private static Map<Long, Double> scores(long assignment, double value) {
        Map<Long, Double> map = new HashMap<>();
        for (RubricItem item : context.assignments().rubricItems(assignment)) {
            map.put(item.getId(), value);
        }
        return map;
    }
}
