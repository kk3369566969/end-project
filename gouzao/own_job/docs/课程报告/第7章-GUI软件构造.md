# 第 7 章 GUI 软件构造

## 课程报告 · 教材第 7 章（7.1~7.7）

## 摘要

本章对应教材第 7 章：GUI 简介、GUI 基本元素与设计规范、Java GUI 设计模式（观察者模式、MVC 模式）、事件驱动编程（事件捕捉与处理、焦点与 Tab 顺序）、GUI 设计原则与 GUI 的测试。
项目的界面层是 26 个类、5 561 行，占全部代码的 47.4%，是最「重」也最容易被低估的一层。本章讲四件事：**界面怎么长得一致**（`Theme` 常量 + `Ui` 构件工厂，改配色只改一处）、**事件怎么流动**（EDT、`ActionListener`、`SwingWorker`、`CardLayout` 三态）、**MVC 在桌面程序里到底怎么落地**（Swing 自带一套 MVC，业务层是另一套，两者如何对接）、**GUI 怎么测**（不引入 AssertJ-Swing，用离屏截图 + 人工比对，10 张基线图同时服务回归、手册与报告）。
本章也记录了三个真实的布局坑：`BoxLayout` 把多余高度摊给所有子组件、`StackPanel` 的左对齐、`Theme` 里字体常量的静态初始化顺序——最后一个坑导致启动时字体全变成默认值，排查了一小时。

**关键词：** Swing；FlatLaf；观察者模式；MVC；事件驱动；EDT；SwingWorker；布局管理器；GUI 测试

---

## 7.1 本章知识地图

| 教材小节 | 核心概念 | 在本项目中的落点 | 掌握程度 |
| --- | --- | --- | --- |
| 7.1 GUI 简介 | 事件驱动、消息循环 | Swing 的 EDT 与事件队列 | 理解 + 运用 |
| 7.2.1 GUI 基本元素 | 容器、组件、布局、对话框 | 5 个页面 / 5 个弹窗 / `CardLayout` | 运用 |
| 7.2.2 基本设计规范 | 一致性、对齐、留白、层级 | `Theme` + `Ui` + `StackPanel` | 运用 |
| 7.3.1 观察者模式 | 主题-订阅、事件通知 | `TableModel` 事件、`ActionListener`、`PropertyChangeListener` | 运用 |
| 7.3.2 MVC 模式 | 模型-视图-控制器分离 | `domain/service` 为模型，`ui` 为视图，`ActionListener` 充当控制器 | 运用并说明差异 |
| 7.4.1 事件捕捉与处理 | 监听器注册、事件对象 | 按钮、表格双击、文本变更、窗口关闭 | 运用 |
| 7.4.2 焦点事件与 Tab 顺序 | 键盘可达性、焦点遍历 | 打分窗口的 Tab 顺序与回车默认按钮 | 运用 |
| 7.5 案例分析与实践 | 从线框到实现 | 打分窗口的三次重构（R6） | 迁移 |
| 7.6.1 GUI 的设计原则 | 减少记忆负担、即时反馈 | 状态徽标、空态提示、错误就地提示 | 运用 |
| 7.6.2 GUI 的测试 | 自动化 / 手工 / 截图 | 离屏截图 10 张 + 人工比对 | 运用并有取舍 |

---

## 7.2 界面骨架：一致性靠「工厂」而不是「自觉」

一个 Swing 项目最容易失控的地方是样式：每个页面各写 `setFont(new Font("微软雅黑", Font.PLAIN, 13))`、各写 `new Color(0x666666)`。改一次配色要全局搜索替换，而且必然漏几处。项目用两个类收敛：

| 类 | 职责 | 不允许出现的东西 |
| --- | --- | --- |
| `Theme` | 颜色、字号、行高、圆角等常量 | 任何布局逻辑、任何业务判断 |
| `Ui` | 构件工厂：`Ui.title()`、`Ui.body()`、`Ui.button()`、`Ui.card()`、`Ui.badge()` | 任何业务逻辑 |

约束写成可检索的形式：**`Theme` 之外不出现 `new Color(`**。这条约束和「注意样式统一」的区别，就是可验证与不可验证的区别。

界面骨架统一为四段：顶部标题与操作区 → 左侧/顶部筛选条 → 中间内容（表格或卡片列表）→ 底部状态与分页。5 个业务页面都遵循这个骨架，用户学会一个页面就会用其余四个。

![图 7-1 登录窗口：品牌区 + 表单区 + 底部版本信息](img/01-login.png)

登录窗口是唯一不需要「骨架」的页面，因为它只做一件事。即使如此，它仍然复用 `Theme` 的配色与 `Ui` 的输入框、按钮构件——**一致性不是「长得一样」，而是「同一个控件在不同页面行为一样」**：按钮高度、圆角、悬停色、禁用态都由工厂决定。

![图 7-2 教师端课程页：标题、操作区、表格与状态徽标](img/02-teacher-course.png)

### 7.2.1 设计规范落到具体数值

| 项 | 规范 | 落地方式 |
| --- | --- | --- |
| 字号层级 | 标题 20 / 小标题 16 / 正文 13 / 辅助 12 | `Theme.FONT_*` 常量 |
| 间距 | 8 的倍数：8 / 16 / 24 | `Ui.gap(n)` 与 `StackPanel` 统一间距 |
| 主色 | 单一主色 + 灰度层级 | `Theme.PRIMARY`，只用于主要按钮与选中态 |
| 表格 | 斑马纹、行高一致、列宽按内容 | `SimpleTableModel` + `tblW` 自适应 |
| 空态 | 明确文案，而非空白表格 | 「暂无数据，请先布置作业」 |
| 危险操作 | 二次确认 + 红色文字 | 删除课程/作业前 `Dialogs.confirm` |
| 文件选择 | 只用系统 `JFileChooser` + 类型过滤器，选完立即校验 | 作业文档 / 提交附件：超过 10 MB 或类型不符当场提示，不等提交才报错 |

「空态」这一条值得单独说：表格没有数据时显示一片空白，用户无法区分「没有数据」和「加载失败」。所有列表页都给了明确文案，这是教材说的「即时反馈」原则的最小实现。

---

## 7.3 观察者模式：Swing 里到处都是，但要会用对

教材 7.3.1 节讲观察者模式。Swing 本身就是观察者模式的巨型实现：组件是主题，监听器是订阅者，EDT 负责派发。项目里用到三种订阅方式，各有适用场景：

| 方式 | 订阅什么 | 项目中的用法 | 注意点 |
| --- | --- | --- | --- |
| `ActionListener` | 按钮点击、菜单选择、回车 | 所有操作按钮 | 回调里不能做长任务，否则冻结界面 |
| `TableModel` 事件 | 表格数据变化 | `SimpleTableModel.setRows(...)` 后自动重绘 | 更新数据要 `fireTableDataChanged()`，不能只改 List |
| `PropertyChangeListener` | 组件属性变化 | 打分 `JSpinner` 变化 → 实时刷新总分 | 要防止「刷新总分」再次触发 `ChangeEvent` 造成死循环 |

第三种的死循环风险是真实存在的：总分 `JLabel` 由 spinner 的 `ChangeListener` 更新，如果更新总分时又改了某个 spinner 的值（例如越界裁剪），就会再次触发监听。解决方式是**在程序性赋值时临时移除监听器**（或用一个 `boolean updating` 标志）。这是观察者模式的经典陷阱：**通知链要有明确的终点。**

附件交互还多一层：**界面不自己判断「文件合不合法」**。`FileStore.validate` 在「选择文件」时就被调一次，
把「类型不支持」「超过 10 MB」直接挡在选文件这一步；提交时服务层会再校验一次，因为界面校验只是体验，不是防线。
两处调用的是同一份规则，所以提示文案也一致。

`SimpleTableModel<T>` 是自制的通用表格模型，用 `Column<T>(标题, 宽度, 取值函数)` 描述列：

```java
public final class Column<T> {
    private final String title;
    private final int width;
    private final Function<T, Object> value;
    // ...
}
```

页面只声明「显示什么」，不写 `getValueAt` 的 `if-else`。这一层抽象让 8 个列表页共用一个模型，也让「新增一列」从改三个方法变成加一行。

---

## 7.4 MVC：Swing 有一套，业务层有一套，怎么对接

教材 7.3.2 节讲 MVC。这里最容易误解的一点是：**Swing 组件自身就是 MVC**——`JTable` 是视图，`TableModel` 是模型，`JTableHeader` 与监听器承担控制；但这套 MVC 只管「组件怎么显示数据」，不管「业务规则」。

项目里的 MVC 是两层的：

![图 7-3 Swing 界面的分层与一次「打分提交」的事件流](img/fig-c7-gui-flow.png)

| MVC 角色 | Swing 内部那一套 | 本项目业务那一套 |
| --- | --- | --- |
| Model | `TableModel`（行数据 + 列定义） | `domain` 实体 / record 读模型 + `service` 业务规则 |
| View | `JTable`、`JPanel` | `MainFrame`、5 个 `Page`、7 个 `Dialog` |
| Controller | 监听器（`ActionListener` 等） | 服务方法调用（`ReviewService.submit`） |

对接方式是「**视图收集输入 → 转成业务对象 → 调服务 → 用返回的读模型刷新视图**」：

```java
private void onSubmit() {
    Map<Long, Double> scores = collectScores();          // ① 视图收集
    String comment = commentArea.getText();
    try {
        ReviewRow saved = reviewService.submit(          // ② 调服务（控制器职责）
                session.user(), taskId, scores, comment);
        tableModel.replaceRow(saved);                    // ③ 用读模型刷新
        Dialogs.info(this, "互评已提交");
    } catch (ValidationException ex) {
        Dialogs.warn(this, ex.getMessage());             // 用户可行动的提示
    }
}
```

三个关键点：

1. **控制器不是类，是「一次方法调用」**。桌面程序没有路由，`ActionListener` 里那几行就是控制器。承认这一点，比硬造一个 `ReviewController` 类更诚实。
2. **视图不持有业务规则**。「评语至少 10 字」在 `ReviewService` 里判断，不在 `ActionListener` 里 `if (comment.length() < 10)`。否则同一条规则会在三个页面各写一遍（这正是重构前的问题）。
3. **服务返回读模型，不返回实体**。视图拿到 `ReviewRow` 就能直接显示，不需要再查作者、再查维度名。**MVC 的「模型」在桌面程序里通常是「为视图定制的读模型」，而不是领域实体**——这是我对教材 MVC 的一个补充。

---

## 7.5 事件驱动：EDT、后台线程与三态窗口

教材 7.4 节讲事件驱动编程。Swing 的规则只有一条但很硬：**所有界面操作必须在 EDT 上执行，所有耗时操作必须不在 EDT 上执行。** 违反前者的表现是随机崩溃，违反后者的表现是界面冻结。

### 7.5.1 事件捕捉与处理

| 事件 | 监听方式 | 项目中的处理 |
| --- | --- | --- |
| 按钮点击 | `ActionListener` | 校验输入 → 调服务 → 刷新 → 提示 |
| 表格双击 | `MouseListener`（`clickCount == 2`） | 打开详情/打分窗口 |
| 回车提交 | `rootPane.setDefaultButton(btn)` | 打分窗口回车即提交 |
| Esc 关闭 | `InputMap` + `ActionMap` 绑定 `ESCAPE` | 所有弹窗统一关闭 |
| 窗口关闭 | `WindowListener.windowClosing` | 置 `closed` 标志，取消未完成的后台任务 |
| 文本变更 | `DocumentListener` | 实时字数统计（20 000 字上限提示） |

其中「回车提交」与「Esc 关闭」是教材 7.4.2 节讲的焦点与键盘可达性。它们不增加任何功能，但决定了这个软件「像不像一个正常的桌面程序」。

### 7.5.2 焦点与 Tab 顺序

打分窗口有 3 个维度 spinner + 1 个评语框 + 2 个按钮。默认的 Tab 顺序按组件添加顺序走，而添加顺序受布局影响（打分列在 `BorderLayout.EAST`，按钮在 `SOUTH`），结果 Tab 会先跳到按钮再回到评语框。

修复不是「调整添加顺序」（会破坏布局语义），而是显式设置焦点遍历策略：

```java
List<Component> order = List.of(spinner1, spinner2, spinner3, commentArea, submitBtn, cancelBtn);
panel.setFocusTraversalPolicy(new FixedOrderFocusTraversalPolicy(order));
panel.setFocusCycleRoot(true);
```

**布局顺序与操作顺序是两件事**，前者服务于视觉，后者服务于键盘用户。这一点在教材里只有一句话，但在实现里必须显式处理。

### 7.5.3 `SwingWorker`：AI 请求的 2.2 秒

AI 调用实测 2.2 秒（871 tokens）。如果同步调用，界面会冻结 2 秒——用户会以为程序卡死，反复点击。实现用 `SwingWorker` 把请求放后台，窗口用 `CardLayout` 管理三态：

```text
打开窗口 → 立即发起请求
  → [加载中：进度条 + 取消]
     ├─ 成功 → [结果：维度表 + 可编辑总评]
     └─ 失败 → [错误原因 + 重试按钮]
```

三个细节：① `done()` 里先检查 `closed` 标志，避免窗口已关闭还去操作已销毁组件；② 请求可取消，取消后不再回写；③ 总评可编辑，展示的是草稿而非结论。

![图 7-4 打分窗口：左侧被评正文，右侧打分列与评语](img/08-review-dialog.png)

![图 7-5 AI 参考意见窗口：建议分 + 可编辑总评 + 采纳按钮](img/09-ai-assist.png)

这两张图放在一起看，能看出「旁路」的设计：AI 窗口是打分窗口之上的一层，关闭它，打分流程完全不受影响。**可删除性在界面上表现为「关掉这个窗口，别的都还在」。**

---

## 7.6 布局：问题往往不是「参数没调对」，而是「布局选错了」

教材 7.5 节用「重构 GUI 构造」做案例。项目里最典型的一次是 R6：打分窗口最初用 `BoxLayout.Y_AXIS` 垂直堆叠，窗口拉高时 `BoxLayout` 把多余高度平均分给所有子组件——表格被拉长、输入框被压成一条缝、按钮浮在中间。

修复不是「给每个组件设最大高度」，而是换布局：

```java
// 重构前：一列到底，剩余高度由 BoxLayout 摊给所有子组件
panel.setLayout(new BoxLayout(panel, BoxLayout.Y_AXIS));

// 重构后：表格吃掉剩余空间，打分列固定 430px，按钮贴底
panel.setLayout(new BorderLayout(16, 0));
panel.add(new JScrollPane(table), BorderLayout.CENTER);
scoreColumn.setPreferredSize(new Dimension(430, 0));
panel.add(scoreColumn, BorderLayout.EAST);
panel.add(actions, BorderLayout.SOUTH);
```

**布局管理器的语义就是它的分配规则**：`BorderLayout` 明确说「中间吃掉剩余空间、四周按 preferred 固定」，`BoxLayout` 说「平均分配」。选错了管理器，调参数只是在跟它对抗。

另外两个坑也值得记：

| 坑 | 现象 | 根因 | 修法 |
| --- | --- | --- | --- |
| `BoxLayout` 拉伸子组件 | 表格越拉越长、按钮浮中间 | `BoxLayout` 按最大尺寸分配剩余空间 | 换 `BorderLayout`，或统一 `setMaximumSize` |
| 左对齐失效 | 卡片宽度不一、居中错位 | `BoxLayout` 子组件默认居中对齐，`StackPanel.add` 未统一 `LEFT_ALIGNMENT` | 统一设置 `setAlignmentX(LEFT_ALIGNMENT)` |
| 字体全变默认值 | 启动后所有文字变成 Dialog 字体 | `Theme` 静态初始化顺序错误：`PREFERRED_FONTS` 在 `FONT_FAMILY` 之前被使用 | 调整常量声明顺序，或用静态方法延迟取字体 |

第三个坑最隐蔽：代码没有编译错误，也没有异常，只是「字体不对」。定位方法是打印 `Theme.FONT_FAMILY` 的初始化结果，发现它取到的是 `null`——因为静态字段按声明顺序初始化，先声明的方法引用了后声明的常量。**Java 的静态初始化顺序是一个容易被忽略的「时间维度」bug。**

---

## 7.7 GUI 的测试：截图也是一种测试

教材 7.6.2 节讨论 GUI 测试。项目选择「离屏截图 + 人工比对」，具体做法：

```java
frame.setUndecorated(true);
frame.setLocation(-4000, -3000);          // 移出可见屏幕，避免抢焦点
frame.pack();
BufferedImage image = new BufferedImage(frame.getWidth(), frame.getHeight(), TYPE_INT_ARGB);
frame.printAll(image.getGraphics());      // 离屏绘制，不需要真实显示
ImageIO.write(image, "png", new File("shots/01-login.png"));
```

10 张基线图的价值有三层：

| 用途 | 说明 |
| --- | --- |
| 排版回归基线 | 每次改界面后重新截图，人工比对文字截断、控件重叠、间距 |
| 用户手册配图 | 手册里的界面截图直接取自基线，不重复截图 |
| 设计文档配图 | 课程报告里的界面图同样复用 |

**一次投入，三处复用。** 这也是我选择截图方案而不是 UI 自动化的重要理由：截图是「给人看的产物」，而 `Robot` 脚本只产出「通过/失败」，对排版问题几乎无感。

但截图的局限必须说清：**它测不到交互**。按钮点下去是否真的提交、Tab 顺序是否正确、异步请求失败时提示是否出现——这些只能人工点一遍。所以项目的界面验收是「截图 + 手工清单」：

| 验收项 | 判据 |
| --- | --- |
| 登录 → 主窗口 | 角色不同，导航项不同 |
| 建课 → 布置作业 → 发布 | 状态徽标从「草稿」变「开放提交」 |
| 学生提交 → 教师分配 → 学生打分 | 任务列表从「待互评」变「已完成」 |
| 分数越界 / 评语过短 | 就地提示，不弹堆栈 |
| AI 失败（断网） | 窗口内提示原因，可重试，手动打分不受影响 |
| 窗口拉伸 | 表格吃掉空间、打分列不变形、按钮贴底 |

---

## 7.8 达到的效果

| 效果 | 证据 | 数值 |
| --- | --- | --- |
| 样式一致、可一处修改 | `Theme` + `Ui` | `Theme` 外 0 处 `new Color(` |
| 界面与业务隔离 | `grep java.sql` 在 `ui` 包无输出 | 0 处；页面只调服务 |
| 长任务不阻塞界面 | AI 请求 2.2 秒 | 界面可交互，三态提示 |
| 布局稳定 | 截图回归 | 任意拉伸不错位（R6 后） |
| 排版回归有基线 | `shots/` 10 张 | 每次改界面后比对 |
| 界面规模可控 | 统计 | 26 类 / 5 561 行 / 5 页面 / 7 窗口与弹窗 |
| 键盘可达 | Tab 顺序 + 回车 + Esc | 打分全流程可不碰鼠标完成 |

---

## 7.9 深层思考

第一个体会：**Swing 的 MVC 和教材里的 MVC 不是同一个东西。** 教材的 MVC 是「模型-视图-控制器」，Swing 组件内部实现了它（`JTable`/`TableModel`），但那只解决「组件怎么显示数据」。业务意义上的 MVC 需要另外一套：`domain`+`service` 是模型，`ui` 是视图，`ActionListener` 里那几行是控制器。刚学时我以为「用了 Swing 就等于用了 MVC」，做完才发现**框架自带的模式只覆盖了框架自己的问题域**。

第二个体会关于「布局是语义，不是参数」。我最初调 `BoxLayout` 调了两小时：设最大高度、设最小高度、包一层 `JPanel`……效果都不对。换成 `BorderLayout` 之后一行参数都没调就对了。原因是我一直在用「约束」去对抗「分配规则」。**选布局管理器，本质上是在回答「这块空间该由谁来决定大小」；答错了，参数怎么调都是错的。**

第三个体会是「事件驱动的隐式控制流」。按钮点一下，代码可能跳到三个类之外再回来，中间还可能被异步回调打断。这种隐式跳转是 GUI 调试困难的主要原因。我的应对是给关键流程编号（对应顺序图的步骤号写进注释），并在异步回调里显式检查状态（`closed` 标志）。**显式化是控制复杂度的唯一手段**——不管是把规则从 `if` 搬进表，还是把隐式回调写成有名字的方法。

第四个体会是 GUI 测试的成本结构。写 `Robot` 脚本的成本不在「写」，而在「维护」：换个分辨率、换个 JDK 版本、换个主题，脚本就可能红。截图方案的成本在「看」，但它的产物是人能直接判断的图像。**在课程作业的约束下，「便宜但需要人看一眼」比「昂贵但看起来自动」更划算。** 这不是否定自动化，而是承认不同阶段的投入产出比不同。

---

## 7.10 本章自评

| 评分点 | 自评 | 依据 |
| --- | --- | --- |
| 界面一致性 | 好 | `Theme`/`Ui` + 可 grep 约束 + 规范数值表 |
| 观察者模式 | 好 | 三种订阅方式 + 死循环陷阱 |
| MVC 落地 | 好 | 两套 MVC 的对照 + 控制器职责说明 |
| 事件驱动 | 好 | EDT/后台线程分工 + 三态窗口 + 焦点顺序 |
| 布局问题分析 | 好 | R6 前后对比 + 三个坑（含静态初始化顺序） |
| GUI 测试 | 好 | 截图方案 + 三种复用 + 手工验收清单 + 局限 |
| 不足 | — | 无 UI 自动化；未做高 DPI 与不同主题适配测试；无国际化 |

---

## 7.11 与后续章节的衔接

本章讲完界面层。第 8 章转向数据库（界面上的统计与列表，最终都落到 SQL 与事务），第 9 章把本章用到的观察者、工厂、读模型放进复用与模式的整体讨论，《项目设计文档》第 10 章的三态窗口是「策略 + 空对象 + 异步」的综合案例。

## 参考文献

1. 本课程教材. 第 7 章 GUI 软件构造（7.1~7.7）.
2. Oracle. Java Swing Tutorial[EB/OL]. https://docs.oracle.com/javase/tutorial/uiswing/, 2021.
3. FormDev Software. FlatLaf — Flat Look and Feel Documentation[EB/OL]. https://www.formdev.com/flatlaf/, 2024.
4. Gamma E, Helm R, Johnson R, Vlissides J. 设计模式: 可复用面向对象软件的基础[M]. 北京: 机械工业出版社, 2000.
