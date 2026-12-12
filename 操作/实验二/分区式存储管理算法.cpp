#include <stdio.h>
#include <stdlib.h>

#define MAX_PARTITIONS 10
#define MAX_PROCESSES 10

// 空闲分区结构
typedef struct {
    int start_address;
    int size;
} Partition;

// 进程请求结构
typedef struct {
    int process_id;
    int required_memory;
} Process;

// 显示当前空闲分区列表
void print_partitions(Partition partitions[], int partition_count) {
    printf("\n空闲分区列表:\n");
    for (int i = 0; i < partition_count; i++) {
        printf("分区 %d: 起始地址 %d, 大小 %d\n", i + 1, partitions[i].start_address, partitions[i].size);
    }
    printf("空闲分区剩余大小: ");
    for (int i = 0; i < partition_count; i++) {
        printf("%d", partitions[i].size);
        if (i < partition_count - 1) {
            printf("-->");
        }
    }
    printf("\n\n");
}

// 显示分配后空闲分区列表
void print_partitions1(Partition partitions[], int partition_count) {
    printf("分配后的空闲分区列表:\n");

    // 打印各个分区的详细信息
    for (int i = 0; i < partition_count; i++) {
        printf("分区 %d: 起始地址 %d, 大小 %d\n", i + 1, partitions[i].start_address, partitions[i].size);
    }

    // 打印各分区的剩余大小
    printf("空闲分区剩余大小: ");
    for (int i = 0; i < partition_count; i++) {
        printf("%d", partitions[i].size);
        if (i < partition_count - 1) {
            printf("-->");
        }
    }
    printf("\n\n");
}




// 初始化空闲分区
void initialize_partitions(Partition partitions[], int *partition_count) {
    printf("请输入空闲分区的数量: ");
    scanf("%d", partition_count);

    for (int i = 0; i < *partition_count; i++) {
        printf("请输入第 %d 个分区的起始地址和大小: ", i + 1);
        scanf("%d %d", &partitions[i].start_address, &partitions[i].size);
    }
}

// 初始化进程请求
void initialize_processes(Process processes[], int *process_count) {
    printf("请输入进程请求的数量: ");
    scanf("%d", process_count);

    for (int i = 0; i < *process_count; i++) {
        printf("请输入第 %d 个进程的ID和所需内存: ", i + 1);
        scanf("%d %d", &processes[i].process_id, &processes[i].required_memory);
    }
}
//统一的更新函数和打印函数
void update_partition(Partition *partition, int allocated_memory) {
    partition->start_address += allocated_memory;
    partition->size -= allocated_memory;
}

// 首次适应算法
void first_fit(Partition partitions[], int partition_count, Process processes[], int process_count) {
    printf("首次适应算法分配结果:\n");
    Partition temp_partitions[MAX_PARTITIONS];
    for (int i = 0; i < partition_count; i++) {
        temp_partitions[i] = partitions[i]; // 复制原始分区数据
    }

    for (int i = 0; i < process_count; i++) {
        int allocated = 0;
        for (int j = 0; j < partition_count; j++) {
            if (temp_partitions[j].size >= processes[i].required_memory) {
                printf("进程 %d （大小：%d）被分配到分区 %d（起始地址: %d, 大小: %d）	",
                       processes[i].process_id, processes[i].required_memory,j + 1,
                       temp_partitions[j].start_address, temp_partitions[j].size);
                update_partition(temp_partitions[j],processes[i].required_memory);
//                temp_partitions[j].start_address += processes[i].required_memory;
//                temp_partitions[j].size -= processes[i].required_memory;
                allocated = 1;
                for (int i = 0; i < partition_count; i++) {
        			printf("%d", temp_partitions[i].size);
        			if (i < partition_count - 1) {
            			printf("-->");
        			}
    			}
    			printf("\n");
                break;
            }
        }
        if (!allocated) {
            printf("进程 %d 分配失败：没有足够的内存\n", processes[i].process_id);
        }
    }
    print_partitions1(temp_partitions, partition_count);
}

// 最佳适应算法
void best_fit(Partition partitions[], int partition_count, Process processes[], int process_count) {
    printf("最佳适应算法分配结果:\n");
    Partition temp_partitions[MAX_PARTITIONS];
    for (int i = 0; i < partition_count; i++) {
        temp_partitions[i] = partitions[i]; // 复制原始分区数据
    }

    for (int i = 0; i < process_count; i++) {
        int allocated = 0;
        int best_fit_index = -1;
        int min_diff = 1000000; // 初始化为一个非常大的值
        
        for (int j = 0; j < partition_count; j++) {
            if (temp_partitions[j].size >= processes[i].required_memory) {
                int diff = temp_partitions[j].size - processes[i].required_memory;
                if (diff < min_diff) {
                    min_diff = diff;
                    best_fit_index = j;
                }
            }
        }

        if (best_fit_index != -1) {
            printf("进程 %d （大小：%d）被分配到分区 %d（起始地址: %d, 大小: %d）	",
                   processes[i].process_id, processes[i].required_memory,best_fit_index + 1,
                   temp_partitions[best_fit_index].start_address, temp_partitions[best_fit_index].size);
            update_partition(temp_partitions[j],processes[i].required_memory);
//            temp_partitions[best_fit_index].start_address += processes[i].required_memory;
//            temp_partitions[best_fit_index].size -= processes[i].required_memory;
            for (int i = 0; i < partition_count; i++) {
        		printf("%d", temp_partitions[i].size);
        		if (i < partition_count - 1) {
            		printf("-->");
        		}
    		}
    		printf("\n");
        } else {
            printf("进程 %d 分配失败：没有足够的内存\n", processes[i].process_id);
        }
    }
    print_partitions1(temp_partitions, partition_count);
}

// 最坏适应算法
void worst_fit(Partition partitions[], int partition_count, Process processes[], int process_count) {
    printf("最坏适应算法分配结果:\n");
    Partition temp_partitions[MAX_PARTITIONS];
    for (int i = 0; i < partition_count; i++) {
        temp_partitions[i] = partitions[i]; // 复制原始分区数据
    }

    for (int i = 0; i < process_count; i++) {
        int allocated = 0;
        int worst_fit_index = -1;
        int max_diff = -1; // 初始化为一个非常小的值
        
        for (int j = 0; j < partition_count; j++) {
            if (temp_partitions[j].size >= processes[i].required_memory) {
                int diff = temp_partitions[j].size - processes[i].required_memory;
                if (diff > max_diff) {
                    max_diff = diff;
                    worst_fit_index = j;
                }
            }
        }

        if (worst_fit_index != -1) {
            printf("进程 %d （大小：%d）被分配到分区 %d（起始地址: %d, 大小: %d）	",
                   processes[i].process_id, processes[i].required_memory,worst_fit_index + 1,
                   temp_partitions[worst_fit_index].start_address, temp_partitions[worst_fit_index].size);
            update_partition(temp_partitions[j],processes[i].required_memory);
//            temp_partitions[worst_fit_index].start_address += processes[i].required_memory;
//            temp_partitions[worst_fit_index].size -= processes[i].required_memory;
            for (int i = 0; i < partition_count; i++) {
        		printf("%d", temp_partitions[i].size);
        		if (i < partition_count - 1) {
            		printf("-->");
        		}
    		}
    		printf("\n");
        } else {
            printf("进程 %d 分配失败：没有足够的内存\n", processes[i].process_id);
        }
    }
    print_partitions1(temp_partitions, partition_count);
}

int main() {
    Partition partitions[MAX_PARTITIONS];
    Process processes[MAX_PROCESSES];
    int partition_count, process_count;

    // 初始化内存分区和进程请求
    initialize_partitions(partitions, &partition_count);
    initialize_processes(processes, &process_count);
    
    // 显示初始的空闲分区
    print_partitions(partitions, partition_count);

    // 应用三个算法
    first_fit(partitions, partition_count, processes, process_count);
    best_fit(partitions, partition_count, processes, process_count);
    worst_fit(partitions, partition_count, processes, process_count);
    
    return 0;
}



//// 初始化空闲分区
//void initialize_partitions(Partition partitions[], int *partition_count) {
//    // 示例：初始化空闲分区（起始地址，大小）
//    partitions[0].start_address = 0;
//    partitions[0].size = 100;
//    
//    partitions[1].start_address = 200;
//    partitions[1].size = 300;
//    
//    partitions[2].start_address = 550;
//    partitions[2].size = 150;
//    
//    partitions[3].start_address = 800;
//    partitions[3].size = 200;
//
//    *partition_count = 4;
//}
//
//// 初始化进程请求
//void initialize_processes(Process processes[], int *process_count) {
//    // 示例：初始化进程请求（进程ID，所需内存）
//    processes[0].process_id = 1;
//    processes[0].required_memory = 120;
//    
//    processes[1].process_id = 2;
//    processes[1].required_memory = 250;
//    
//    processes[2].process_id = 3;
//    processes[2].required_memory = 100;
//
//    processes[3].process_id = 4;
//    processes[3].required_memory = 200;
//
//    *process_count = 4;
//}
//

