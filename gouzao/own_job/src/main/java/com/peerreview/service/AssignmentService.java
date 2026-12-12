package com.peerreview.service;

import com.peerreview.common.AppLogger;
import com.peerreview.common.FileStore;
import com.peerreview.common.Text;
import com.peerreview.common.ValidationException;
import com.peerreview.dao.AssignmentDao;
import com.peerreview.dao.CourseDao;
import com.peerreview.dao.ReviewDao;
import com.peerreview.dao.ReviewTaskDao;
import com.peerreview.dao.SubmissionDao;
import com.peerreview.domain.Assignment;
import com.peerreview.domain.AssignmentStatus;
import com.peerreview.domain.Course;
import com.peerreview.domain.RubricItem;
import com.peerreview.domain.RubricValidator;
import com.peerreview.domain.User;

import java.nio.file.Path;
import java.time.LocalDateTime;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * 作业与评分细则的业务规则入口。
 *
 * <p>集中了三条关键规则：① 细则权重合计必须为 100%；② 分值区间合法；
 * ③ 作业状态只能沿既有流程流转（草稿 → 开放提交 → 互评中 → 已结束）。</p>
 */
public final class AssignmentService {

    /** 作业状态流转表（表驱动，新增状态只需改这一处）。 */
    private static final Map<AssignmentStatus, Set<AssignmentStatus>> TRANSITIONS = new EnumMap<>(AssignmentStatus.class);

    static {
        TRANSITIONS.put(AssignmentStatus.DRAFT, Set.of(AssignmentStatus.PUBLISHED));
        TRANSITIONS.put(AssignmentStatus.PUBLISHED, Set.of(AssignmentStatus.DRAFT, AssignmentStatus.CLOSED));
        TRANSITIONS.put(AssignmentStatus.ALLOCATED, Set.of(AssignmentStatus.CLOSED));
        TRANSITIONS.put(AssignmentStatus.CLOSED, Set.of());
    }

    private final AssignmentDao assignmentDao;
    private final CourseDao courseDao;
    private final SubmissionDao submissionDao;
    private final ReviewTaskDao reviewTaskDao;
    private final ReviewDao reviewDao;

    public AssignmentService(AssignmentDao assignmentDao,
                             CourseDao courseDao,
                             SubmissionDao submissionDao,
                             ReviewTaskDao reviewTaskDao,
                             ReviewDao reviewDao) {
        this.assignmentDao = assignmentDao;
        this.courseDao = courseDao;
        this.submissionDao = submissionDao;
        this.reviewTaskDao = reviewTaskDao;
        this.reviewDao = reviewDao;
    }

    public List<Assignment> listByCourse(long courseId) {
        return assignmentDao.findByCourse(courseId);
    }

    public List<Assignment> listAll() {
        return assignmentDao.findAll();
    }

    public Assignment require(long assignmentId) {
        return assignmentDao.findById(assignmentId)
                .orElseThrow(() -> new ValidationException("作业不存在或已被删除"));
    }

    public List<RubricItem> rubricItems(long assignmentId) {
        return assignmentDao.findRubricItems(assignmentId);
    }

    /** 新建作业（默认草稿状态）。 */
    public Assignment create(User teacher, long courseId, Assignment draft) {
        return create(teacher, courseId, draft, null);
    }

    /**
     * 新建作业，可同时附带教师发布的作业文档。
     *
     * @param attachment 教师选择的本地文件；为空表示不发布附件
     */
    public Assignment create(User teacher, long courseId, Assignment draft, Path attachment) {
        requireTeacher(teacher);
        Course course = courseDao.findById(courseId)
                .orElseThrow(() -> new ValidationException("课程不存在"));
        if (course.getTeacherId() != teacher.getId()) {
            throw new ValidationException("只能给自己开设的课程布置作业");
        }
        validate(draft);
        draft.setCourseId(courseId);
        draft.setStatus(AssignmentStatus.DRAFT);
        draft.setCreatedAt(LocalDateTime.now());
        FileStore.StoredFile stored = attachment == null ? null : FileStore.save(attachment, "assignments");
        if (stored != null) {
            draft.setAttachmentPath(stored.path());
            draft.setAttachmentName(stored.name());
        }
        long id;
        try {
            id = assignmentDao.insert(draft);
        } catch (RuntimeException ex) {
            if (stored != null) {
                FileStore.deleteQuietly(stored.path());
            }
            throw ex;
        }
        draft.setId(id);
        AppLogger.get().info("创建作业：" + draft.getTitle() + "（" + draft.getRubricItems().size() + " 条细则"
                + (stored == null ? "" : "，附件 " + stored.name()) + "）");
        return draft;
    }

    public void update(User teacher, Assignment assignment) {
        update(teacher, assignment, null, false);
    }

    /**
     * 修改作业。
     *
     * <p>两条硬约束：① 互评开始后评分细则锁定——同一份提交的不同评审必须基于同一套标准，
     * 否则汇总分不可比；② 附件可替换或移除，旧文件在新记录落库后才删除。</p>
     *
     * @param attachment      新附件；为空表示不改动附件
     * @param removeAttachment 是否移除已有附件
     */
    public void update(User teacher, Assignment assignment, Path attachment, boolean removeAttachment) {
        requireTeacher(teacher);
        Assignment existing = require(assignment.getId());
        if (existing.getCourseId() != assignment.getCourseId()) {
            throw new ValidationException("不能把作业移动到其他课程");
        }
        if (rubricLocked(existing) && rubricChanged(existing.getRubricItems(), assignment.getRubricItems())) {
            throw new ValidationException("该作业已进入「" + existing.getStatus().label()
                    + "」阶段，评分细则已锁定，不能再增删或修改维度");
        }
        validate(assignment);
        FileStore.StoredFile stored = attachment == null ? null : FileStore.save(attachment, "assignments");
        String previous = existing.getAttachmentPath();
        if (stored != null) {
            assignment.setAttachmentPath(stored.path());
            assignment.setAttachmentName(stored.name());
        } else if (removeAttachment) {
            assignment.setAttachmentPath(null);
            assignment.setAttachmentName(null);
        } else {
            assignment.setAttachmentPath(previous);
            assignment.setAttachmentName(existing.getAttachmentName());
        }
        try {
            assignmentDao.update(assignment);
        } catch (RuntimeException ex) {
            if (stored != null) {
                FileStore.deleteQuietly(stored.path());
            }
            throw ex;
        }
        if (previous != null && !previous.equals(assignment.getAttachmentPath())) {
            FileStore.deleteQuietly(previous);
        }
        AppLogger.get().info("修改作业：" + assignment.getTitle()
                + (stored == null ? "" : "（附件更新为 " + stored.name() + "）"));
    }

    /** 状态流转，非法流转（如草稿直接关闭）会被拒绝。 */
    public void changeStatus(User teacher, long assignmentId, AssignmentStatus target) {
        requireTeacher(teacher);
        Assignment assignment = require(assignmentId);
        AssignmentStatus current = assignment.getStatus();
        if (current == target) {
            return;
        }
        if (!TRANSITIONS.getOrDefault(current, Set.of()).contains(target)) {
            throw new ValidationException("当前状态「" + current.label() + "」不能变更为「" + target.label() + "」");
        }
        assignmentDao.updateStatus(assignmentId, target);
        AppLogger.get().info("作业状态变更：" + assignment.getTitle() + " " + current.label() + " → " + target.label());
    }

    /** 删除作业：按「评分类 → 任务 → 提交 → 作业」顺序清理，避免留下孤儿数据。 */
    public void deleteCascade(long assignmentId) {
        reviewDao.deleteByAssignment(assignmentId);
        reviewTaskDao.deleteByAssignment(assignmentId);
        submissionDao.deleteByAssignment(assignmentId);
        assignmentDao.delete(assignmentId);
        AppLogger.get().info("删除作业 id=" + assignmentId + " 及其关联数据");
    }

    public void delete(User teacher, long assignmentId) {
        requireTeacher(teacher);
        Assignment assignment = require(assignmentId);
        deleteCascade(assignmentId);
        AppLogger.get().info("教师删除作业：" + assignment.getTitle());
    }

    /** 校验作业字段与评分细则，供服务层与界面层共用。 */
    public void validate(Assignment assignment) {
        assignment.setTitle(Text.requireText(assignment.getTitle(), "作业名称", 128));
        assignment.setDescription(Text.requireText(assignment.getDescription(), "作业要求", 2000));
        if (assignment.getReviewersPerSubmission() < 1 || assignment.getReviewersPerSubmission() > 10) {
            throw new ValidationException("每份作业的评审人数应在 1 ~ 10 之间");
        }
        if (assignment.getReviewStartAt() != null && assignment.getReviewDeadline() != null
                && !assignment.getReviewDeadline().isAfter(assignment.getReviewStartAt())) {
            throw new ValidationException("互评截止时间必须晚于互评开始时间");
        }
        validateRubric(assignment.getRubricItems());
    }

    /** 细则校验委托给领域校验器，保证界面、服务与测试共用同一套规则。 */
    public void validateRubric(List<RubricItem> items) {
        RubricValidator.validate(items);
    }

    /** 互评任务生成后细则即锁定；草稿与开放提交阶段仍可调整。 */
    private boolean rubricLocked(Assignment assignment) {
        return assignment.getStatus() == AssignmentStatus.ALLOCATED
                || assignment.getStatus() == AssignmentStatus.CLOSED;
    }

    private boolean rubricChanged(List<RubricItem> before, List<RubricItem> after) {
        if (before.size() != after.size()) {
            return true;
        }
        for (int i = 0; i < before.size(); i++) {
            RubricItem left = before.get(i);
            RubricItem right = after.get(i);
            if (!left.getName().equals(right.getName())
                    || left.getWeight() != right.getWeight()
                    || Math.abs(left.getMinScore() - right.getMinScore()) > 1e-9
                    || Math.abs(left.getMaxScore() - right.getMaxScore()) > 1e-9) {
                return true;
            }
        }
        return false;
    }

    private void requireTeacher(User user) {
        if (!user.isTeacher()) {
            throw new ValidationException("只有教师可以维护作业");
        }
    }
}
