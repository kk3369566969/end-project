#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <string.h>

// 定义作业结构体，包含作业的相关属性
typedef struct {
    int job_id;            // 作业编号
    int arrival_time;      // 到达时间
    int burst_time;        // 执行时间
    int start_time;        // 开始执行时间
    int completion_time;   // 完成时间
    int wait_time;         // 等待时间
    float turnaround_time; // 周转时间
    float weighted_turnaround_time; // 带权周转时间
    bool is_completed;     // 是否完成
} Job;

// 比较函数，用于按照到达时间对作业排序
int compare(const void* a, const void* b) {
    return ((Job*)a)->arrival_time - ((Job*)b)->arrival_time;
}

// 先来先服务 (FCFS) 调度算法
void fcfs(Job jobs[], int n) {
    int current_time = 0; // 当前时间
    float total_turnaround_time = 0; // 总周转时间
    float total_weighted_turnaround_time = 0; // 总带权周转时间

    printf("\nFCFS:\n");
    printf("job_id\tarrival_time\tburst_time\tstart_time\tcompletion_time\twait_time\tturnaround_time\tweighted_turnaround_time\n");

    for (int i = 0; i < n; i++) {
        if (current_time < jobs[i].arrival_time) {
            current_time = jobs[i].arrival_time;
        }

        jobs[i].start_time = current_time;
        jobs[i].completion_time = current_time + jobs[i].burst_time;
        jobs[i].wait_time = jobs[i].start_time - jobs[i].arrival_time;
        jobs[i].turnaround_time = jobs[i].completion_time - jobs[i].arrival_time;
        jobs[i].weighted_turnaround_time = jobs[i].turnaround_time / jobs[i].burst_time;

        total_turnaround_time += jobs[i].turnaround_time;
        total_weighted_turnaround_time += jobs[i].weighted_turnaround_time;

        printf("%d\t%d\t\t%d\t\t%d\t\t%d\t\t%d\t\t%.2f\t\t%.2f\n",
               jobs[i].job_id, jobs[i].arrival_time, jobs[i].burst_time,
               jobs[i].start_time, jobs[i].completion_time, jobs[i].wait_time,
               jobs[i].turnaround_time, jobs[i].weighted_turnaround_time);

        current_time += jobs[i].burst_time;
    }

    printf("\n平均周转时间: %.2f\n", total_turnaround_time / n);
    printf("带权平均周转时间: %.2f\n", total_weighted_turnaround_time / n);
}

// 短作业优先 (SJF) 调度算法
void sjf(Job jobs[], int n) {
    int current_time = 0, completed = 0; // 当前时间和已完成作业数
    float total_turnaround_time = 0; // 总周转时间
    float total_weighted_turnaround_time = 0; // 总带权周转时间

    for (int i = 0; i < n; i++) {
        jobs[i].is_completed = false;
    }

    printf("\nSJF:\n");
    printf("job_id\tarrival_time\tburst_time\tstart_time\tcompletion_time\twait_time\tturnaround_time\tweighted_turnaround_time\n");

    while (completed < n) {
        int idx = -1;
        int min_burst_time = 1e9;

        for (int i = 0; i < n; i++) {
            if (jobs[i].arrival_time <= current_time && !jobs[i].is_completed && jobs[i].burst_time < min_burst_time) {
                min_burst_time = jobs[i].burst_time;
                idx = i;
            }
        }

        if (idx == -1) {
            int next_arrival_time = 1e9;
            for (int i = 0; i < n; i++) {
                if (!jobs[i].is_completed && jobs[i].arrival_time > current_time && jobs[i].arrival_time < next_arrival_time) {
                    next_arrival_time = jobs[i].arrival_time;
                }
            }
            current_time = next_arrival_time;
            continue;
        }

        jobs[idx].start_time = current_time;
        jobs[idx].completion_time = current_time + jobs[idx].burst_time;
        jobs[idx].wait_time = jobs[idx].start_time - jobs[idx].arrival_time;
        jobs[idx].turnaround_time = jobs[idx].completion_time - jobs[idx].arrival_time;
        jobs[idx].weighted_turnaround_time = jobs[idx].turnaround_time / jobs[idx].burst_time;

        total_turnaround_time += jobs[idx].turnaround_time;
        total_weighted_turnaround_time += jobs[idx].weighted_turnaround_time;

        printf("%d\t%d\t\t%d\t\t%d\t\t%d\t\t%d\t\t%.2f\t\t%.2f\n",
               jobs[idx].job_id, jobs[idx].arrival_time, jobs[idx].burst_time,
               jobs[idx].start_time, jobs[idx].completion_time, jobs[idx].wait_time,
               jobs[idx].turnaround_time, jobs[idx].weighted_turnaround_time);

        current_time += jobs[idx].burst_time;
        jobs[idx].is_completed = true;
        completed++;
    }

    printf("\n平均周转时间: %.2f\n", total_turnaround_time / n);
    printf("带权平均周转时间: %.2f\n", total_weighted_turnaround_time / n);
}

// 最高响应比优先 (HRN) 调度算法
void hrn(Job jobs[], int n) {
    int current_time = 0;
    int completed = 0;
    float total_turnaround_time = 0;
    float total_weighted_turnaround_time = 0;

    printf("\nHRN:\n");
    printf("job_id\tarrival_time\tburst_time\tstart_time\tcompletion_time\twait_time\tturnaround_time\tweighted_turnaround_time\n");

    while (completed < n) {
        int idx = -1;
        float max_response_ratio = -1.0;

        for (int i = 0; i < n; i++) {
            if (jobs[i].arrival_time <= current_time && jobs[i].completion_time == 0) {
                float response_ratio = (current_time - jobs[i].arrival_time + jobs[i].burst_time) / (float)jobs[i].burst_time;
                if (response_ratio > max_response_ratio) {
                    max_response_ratio = response_ratio;
                    idx = i;
                }
            }
        }

        if (idx != -1) {
            jobs[idx].start_time = current_time;
            jobs[idx].completion_time = current_time + jobs[idx].burst_time;
            jobs[idx].wait_time = jobs[idx].start_time - jobs[idx].arrival_time;
            jobs[idx].turnaround_time = jobs[idx].completion_time - jobs[idx].arrival_time;
            jobs[idx].weighted_turnaround_time = jobs[idx].turnaround_time / jobs[idx].burst_time;

            total_turnaround_time += jobs[idx].turnaround_time;
            total_weighted_turnaround_time += jobs[idx].weighted_turnaround_time;

            printf("%d\t%d\t\t%d\t\t%d\t\t%d\t\t%d\t\t%.2f\t\t%.2f\n",
                   jobs[idx].job_id, jobs[idx].arrival_time, jobs[idx].burst_time,
                   jobs[idx].start_time, jobs[idx].completion_time, jobs[idx].wait_time,
                   jobs[idx].turnaround_time, jobs[idx].weighted_turnaround_time);

            current_time += jobs[idx].burst_time;
            completed++;
        } else {
            int next_arrival_time = 1e9;
            for (int i = 0; i < n; i++) {
                if (jobs[i].completion_time == 0 && jobs[i].arrival_time > current_time && jobs[i].arrival_time < next_arrival_time) {
                    next_arrival_time = jobs[i].arrival_time;
                }
            }
            current_time = next_arrival_time;
        }
    }

    printf("\n平均周转时间: %.2f\n", total_turnaround_time / n);
    printf("带权平均周转时间: %.2f\n", total_weighted_turnaround_time / n);
}

int main() {
    int n = 0;
    printf("Please input n: ");
    scanf("%d", &n);

    Job* jobs = (Job*)malloc(n * sizeof(Job));
    printf("Please input job_id, arrival_time, burst_time:\n");

    for (int i = 0; i < n; i++) {
        scanf("%d %d %d", &jobs[i].job_id, &jobs[i].arrival_time, &jobs[i].burst_time);
        jobs[i].completion_time = 0;
    }

    qsort(jobs, n, sizeof(Job), compare);

    Job* fcfs_jobs = (Job*)malloc(n * sizeof(Job));
    Job* sjf_jobs = (Job*)malloc(n * sizeof(Job));
    Job* hrn_jobs = (Job*)malloc(n * sizeof(Job));

    memcpy(fcfs_jobs, jobs, n * sizeof(Job));
    memcpy(sjf_jobs, jobs, n * sizeof(Job));
    memcpy(hrn_jobs, jobs, n * sizeof(Job));

    fcfs(fcfs_jobs, n);
    sjf(sjf_jobs, n);
    hrn(hrn_jobs, n);

    free(jobs);
    free(fcfs_jobs);
    free(sjf_jobs);
    free(hrn_jobs);

    return 0;
}

/*下面为不带周转时间计算的代码*/
//#include <stdio.h>
//#include <stdlib.h>
//#include <stdbool.h>
//#include <cstring>
//
//// 定义作业结构体，包含作业的相关属性
//typedef struct {
//    int job_id;            // 作业编号
//    int arrival_time;      // 到达时间
//    int burst_time;        // 执行时间
//    int start_time;        // 开始执行时间
//    int completion_time;   // 完成时间
//    int wait_time;         // 等待时间
//    bool is_completed;     // 是否完成
//} Job;
//
//// 比较函数，用于按照到达时间对作业排序
//int compare(const void* a, const void* b) {
//    return ((Job*)a)->arrival_time - ((Job*)b)->arrival_time;
//}
//
//// 先来先服务 (FCFS) 调度算法
//void fcfs(Job jobs[], int n) {
//    int current_time = 0; // 当前时间
//    printf("\nFCFS:\n");
//    printf("job_id\tarrival_time\tburst_time\tstart_time\tcompletion_time\twait_time\n");
//
//    for (int i = 0; i < n; i++) {
//        // 如果当前时间早于作业的到达时间，则空闲到作业到达为止
//        if (current_time < jobs[i].arrival_time) {
//            current_time = jobs[i].arrival_time;
//        }
//
//        // 更新作业的开始时间、完成时间和等待时间
//        jobs[i].start_time = current_time;
//        jobs[i].completion_time = current_time + jobs[i].burst_time;
//        jobs[i].wait_time = jobs[i].start_time - jobs[i].arrival_time;
//
//        // 输出调度信息
//        printf("%d\t%d\t\t%d\t\t%d\t\t%d\t\t%d\n",
//               jobs[i].job_id, jobs[i].arrival_time, jobs[i].burst_time,
//               jobs[i].start_time, jobs[i].completion_time, jobs[i].wait_time);
//
//        // 更新当前时间
//        current_time += jobs[i].burst_time;
//    }
//}
//
//// 短作业优先 (SJF) 调度算法
//void sjf(Job jobs[], int n) {
//    int current_time = 0, completed = 0; // 当前时间和已完成作业数
//
//    // 初始化所有作业的完成状态为未完成
//    for (int i = 0; i < n; i++) {
//        jobs[i].is_completed = false;
//    }
//
//    printf("\nSJF:\n");
//    printf("job_id\tarrival_time\tburst_time\tstart_time\tcompletion_time\twait_time\n");
//
//    while (completed < n) {
//        int idx = -1; // 当前选择的作业索引
//        int min_burst_time = 1e9; // 最小执行时间初始化为一个大值
//
//        // 遍历找到符合条件的最短作业
//        for (int i = 0; i < n; i++) {
//            if (jobs[i].arrival_time <= current_time && !jobs[i].is_completed && jobs[i].burst_time < min_burst_time) {
//                min_burst_time = jobs[i].burst_time;
//                idx = i;
//            }
//        }
//
//        if (idx == -1) {
//            // 如果没有符合条件的作业，跳到下一个到达时间
//            int next_arrival_time = 1e9;
//            for (int i = 0; i < n; i++) {
//                if (!jobs[i].is_completed && jobs[i].arrival_time > current_time && jobs[i].arrival_time < next_arrival_time) {
//                    next_arrival_time = jobs[i].arrival_time;
//                }
//            }
//            current_time = next_arrival_time;
//            continue;
//        }
//
//        // 更新选择作业的时间信息
//        jobs[idx].start_time = current_time;
//        jobs[idx].completion_time = current_time + jobs[idx].burst_time;
//        jobs[idx].wait_time = jobs[idx].start_time - jobs[idx].arrival_time;
//        current_time += jobs[idx].burst_time;
//        jobs[idx].is_completed = true;
//
//        // 输出调度信息
//        printf("%d\t%d\t\t%d\t\t%d\t\t%d\t\t%d\n",
//               jobs[idx].job_id, jobs[idx].arrival_time, jobs[idx].burst_time,
//               jobs[idx].start_time, jobs[idx].completion_time, jobs[idx].wait_time);
//
//        completed++; // 增加完成的作业数
//    }
//}
//
//// 最高响应比优先 (HRN) 调度算法
//void hrn(Job jobs[], int n) {
//    int current_time = 0;
//    int completed = 0; // 已完成作业数
//
//    printf("\nHRN:\n");
//    printf("job_id\tarrival_time\tburst_time\tstart_time\tcompletion_time\twait_time\n");
//
//    while (completed < n) {
//        int idx = -1; // 当前选择的作业索引
//        float max_response_ratio = -1.0; // 最大响应比
//
//        // 遍历找到响应比最高的作业
//        for (int i = 0; i < n; i++) {
//            if (jobs[i].arrival_time <= current_time && jobs[i].completion_time == 0) {
//                float response_ratio = (current_time - jobs[i].arrival_time + jobs[i].burst_time) / (float)jobs[i].burst_time;
//                if (response_ratio > max_response_ratio) {
//                    max_response_ratio = response_ratio;
//                    idx = i;
//                }
//            }
//        }
//
//        if (idx != -1) {
//            // 更新选择作业的时间信息
//            jobs[idx].start_time = current_time;
//            jobs[idx].completion_time = current_time + jobs[idx].burst_time;
//            jobs[idx].wait_time = jobs[idx].start_time - jobs[idx].arrival_time;
//
//            // 输出调度信息
//            printf("%d\t\t%d\t\t%d\t\t%d\t\t%d\t\t%d\n",
//                   jobs[idx].job_id, jobs[idx].arrival_time, jobs[idx].burst_time,
//                   jobs[idx].start_time, jobs[idx].completion_time, jobs[idx].wait_time);
//
//            current_time += jobs[idx].burst_time;
//            completed++; // 增加完成的作业数
//        } else {
//            // 如果没有符合条件的作业，跳到下一个到达时间
//            int next_arrival_time = 1e9;
//            for (int i = 0; i < n; i++) {
//                if (jobs[i].completion_time == 0 && jobs[i].arrival_time > current_time && jobs[i].arrival_time < next_arrival_time) {
//                    next_arrival_time = jobs[i].arrival_time;
//                }
//            }
//            current_time = next_arrival_time;
//        }
//    }
//}
//
//int main() {
//    int n = 0;
//    printf("Please input n: ");
//    scanf("%d", &n);
//
//    // 动态分配作业数组
//    Job* jobs = (Job*)malloc(n * sizeof(Job));
//    printf("Please input job_id, arrival_time, burst_time:\n");
//
//    for (int i = 0; i < n; i++) {
//        scanf("%d %d %d", &jobs[i].job_id, &jobs[i].arrival_time, &jobs[i].burst_time);
//        jobs[i].completion_time = 0; // 初始化完成时间为0
//    }
//
//    // 按到达时间对作业排序
//    qsort(jobs, n, sizeof(Job), compare);
//
//    // 分配用于不同算法的作业数组
//    Job* fcfs_jobs = (Job*)malloc(n * sizeof(Job));
//    Job* sjf_jobs = (Job*)malloc(n * sizeof(Job));
//    Job* hrn_jobs = (Job*)malloc(n * sizeof(Job));
//
//    memcpy(fcfs_jobs, jobs, n * sizeof(Job));
//    memcpy(sjf_jobs, jobs, n * sizeof(Job));
//    memcpy(hrn_jobs, jobs, n * sizeof(Job));
//
//    // 调用调度算法
//    fcfs(fcfs_jobs, n);
//    sjf(sjf_jobs, n);
//    hrn(hrn_jobs, n);
//
//    // 释放内存
//    free(jobs);
//    free(fcfs_jobs);
//    free(sjf_jobs);
//    free(hrn_jobs);
//
//    return 0;
//} 
