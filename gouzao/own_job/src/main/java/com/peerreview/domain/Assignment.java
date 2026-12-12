package com.peerreview.domain;

import com.peerreview.common.Dates;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

/**
 * 作业：课程下的一次互评任务单元，包含评分细则、匿名开关、每人评审份数与计分方式。
 */
public class Assignment {

    private long id;
    private long courseId;
    private String title;
    private String description;
    private LocalDateTime deadline;
    /** 互评开放时间：为空表示互评任务生成后立即开放。 */
    private LocalDateTime reviewStartAt;
    /** 互评截止时间：为空表示不限制互评截止。 */
    private LocalDateTime reviewDeadline;
    private boolean anonymous;
    private int reviewersPerSubmission;
    /** 教师发布的作业文档（附件），存相对应用根目录的路径。 */
    private String attachmentPath;
    private String attachmentName;
    private ScoringMode scoringMode = ScoringMode.NORMALIZED;
    private AssignmentStatus status = AssignmentStatus.DRAFT;
    private LocalDateTime createdAt;
    private List<RubricItem> rubricItems = new ArrayList<>();

    /** 非持久化字段：列表展示用的课程信息。 */
    private String courseName;

    public long getId() {
        return id;
    }

    public void setId(long id) {
        this.id = id;
    }

    public long getCourseId() {
        return courseId;
    }

    public void setCourseId(long courseId) {
        this.courseId = courseId;
    }

    public String getTitle() {
        return title;
    }

    public void setTitle(String title) {
        this.title = title;
    }

    public String getDescription() {
        return description;
    }

    public void setDescription(String description) {
        this.description = description;
    }

    public LocalDateTime getDeadline() {
        return deadline;
    }

    public void setDeadline(LocalDateTime deadline) {
        this.deadline = deadline;
    }

    public LocalDateTime getReviewStartAt() {
        return reviewStartAt;
    }

    public void setReviewStartAt(LocalDateTime reviewStartAt) {
        this.reviewStartAt = reviewStartAt;
    }

    public LocalDateTime getReviewDeadline() {
        return reviewDeadline;
    }

    public void setReviewDeadline(LocalDateTime reviewDeadline) {
        this.reviewDeadline = reviewDeadline;
    }

    public String getAttachmentPath() {
        return attachmentPath;
    }

    public void setAttachmentPath(String attachmentPath) {
        this.attachmentPath = attachmentPath;
    }

    public String getAttachmentName() {
        return attachmentName;
    }

    public void setAttachmentName(String attachmentName) {
        this.attachmentName = attachmentName;
    }

    public boolean hasAttachment() {
        return attachmentPath != null && !attachmentPath.isBlank();
    }

    public boolean isAnonymous() {
        return anonymous;
    }

    public void setAnonymous(boolean anonymous) {
        this.anonymous = anonymous;
    }

    public int getReviewersPerSubmission() {
        return reviewersPerSubmission;
    }

    public void setReviewersPerSubmission(int reviewersPerSubmission) {
        this.reviewersPerSubmission = reviewersPerSubmission;
    }

    public ScoringMode getScoringMode() {
        return scoringMode;
    }

    public void setScoringMode(ScoringMode scoringMode) {
        this.scoringMode = scoringMode;
    }

    public AssignmentStatus getStatus() {
        return status;
    }

    public void setStatus(AssignmentStatus status) {
        this.status = status;
    }

    public LocalDateTime getCreatedAt() {
        return createdAt;
    }

    public void setCreatedAt(LocalDateTime createdAt) {
        this.createdAt = createdAt;
    }

    public List<RubricItem> getRubricItems() {
        return rubricItems;
    }

    public void setRubricItems(List<RubricItem> rubricItems) {
        this.rubricItems = rubricItems == null ? new ArrayList<>() : rubricItems;
    }

    public String getCourseName() {
        return courseName;
    }

    public void setCourseName(String courseName) {
        this.courseName = courseName;
    }

    /** 权重合计，用于细则合法性校验与界面提示。 */
    public int totalWeight() {
        return rubricItems.stream().mapToInt(RubricItem::getWeight).sum();
    }

    /** 是否已过截止时间（无截止时间视为未过期）。 */
    public boolean isOverdue() {
        return deadline != null && LocalDateTime.now().isAfter(deadline);
    }

    /** 互评是否已开放：未设置开放时间时，任务生成即可评。 */
    public boolean isReviewOpenAt(LocalDateTime moment) {
        return reviewStartAt == null || !moment.isBefore(reviewStartAt);
    }

    /** 互评是否已截止：未设置截止时间时永不到期。 */
    public boolean isReviewClosedAt(LocalDateTime moment) {
        return reviewDeadline != null && moment.isAfter(reviewDeadline);
    }

    /** 互评时段是否已配置（两者都为空表示不限制）。 */
    public boolean hasReviewWindow() {
        return reviewStartAt != null || reviewDeadline != null;
    }

    /** 互评时段的展示文字，界面与导出共用一处措辞。 */
    public String reviewWindowLabel() {
        if (!hasReviewWindow()) {
            return "分配后立即开放，不限截止";
        }
        String start = reviewStartAt == null ? "分配后立即开放" : "开启 " + Dates.format(reviewStartAt);
        String end = reviewDeadline == null ? "不限截止" : "截止 " + Dates.format(reviewDeadline);
        return start + " · " + end;
    }

    @Override
    public String toString() {
        return title;
    }
}
