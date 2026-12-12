#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>

#define MAX_PAGES 100 // 最大页面数

// 查找页面是否在内存中，若存在返回索引，否则返回 -1
int findPage(int memory[], int size, int page) {
    for (int i = 0; i < size; i++) {
        if (memory[i] == page)
            return i; // 页面存在，返回索引
    }
    return -1; // 页面不存在，返回 -1
}

// FIFO 页面调度算法实现
void fifo(int pages[], int num_pages, int memory_size) {
    int memory[memory_size]; // 内存块数组
    int front = 0, count = 0, page_faults = 0; // front 是指向第一个内存块的指针
    // 初始化内存为空
    for (int i = 0; i < memory_size; i++) {
        memory[i] = -1;
    }

    printf("\nFIFO 算法：\n");
    printf("页面请求序列：");
    for (int i = 0; i < num_pages; i++) {
        printf("%d ", pages[i]); // 输出页面请求序列
    }
    printf("\n");

    printf("淘汰页面：    ");
    for (int i = 0; i < num_pages; i++) {
        // 如果页面不在内存中（缺页）
        if (findPage(memory, memory_size, pages[i]) == -1) {
            if (memory[front] != -1) { // 如果内存中已有页面，淘汰前一个页面
                printf("%d ", memory[front]);
            } else {
                printf("N ");
            }
            memory[front] = pages[i]; // 将当前页面加载到内存
            front = (front + 1) % memory_size; // 更新指向下一个内存块的指针
            page_faults++; // 增加缺页次数
        } else {
            printf("√ "); // 如果页面在内存中，则输出“√”
        }
    }
    printf("\n总缺页次数：%d\n", page_faults);
    printf("缺页中断率：%.2f%%\n", (page_faults * 100.0) / num_pages); // 计算缺页中断率
}

// LRU 页面调度算法实现
void lru(int pages[], int num_pages, int memory_size) {
    int memory[memory_size], timestamps[memory_size]; // 内存块和时间戳数组
    int time = 0, page_faults = 0; // 时间戳和缺页次数

    // 初始化内存和时间戳为空
    for (int i = 0; i < memory_size; i++) {
        memory[i] = -1;
        timestamps[i] = 0;
    }

    printf("\nLRU 算法：\n");
    printf("页面请求序列：");
    for (int i = 0; i < num_pages; i++) {
        printf("%d ", pages[i]); // 输出页面请求序列
    }
    printf("\n");

    printf("淘汰页面：    ");
    for (int i = 0; i < num_pages; i++) {
        int index = findPage(memory, memory_size, pages[i]);
        if (index == -1) { // 如果页面不在内存中（缺页）
            int lru_index = 0, oldest_time = timestamps[0];

            // 查找最近最少使用的页面
            for (int j = 1; j < memory_size; j++) {
                if (timestamps[j] < oldest_time) {
                    oldest_time = timestamps[j];
                    lru_index = j;
                }
            }

            if (memory[lru_index] != -1) { // 如果需要淘汰页面，输出被淘汰的页面
                printf("%d ", memory[lru_index]);
            } else {
                printf("N ");
            }
            memory[lru_index] = pages[i]; // 替换掉最少使用的页面
            timestamps[lru_index] = ++time; // 更新被替换页面的时间戳
            page_faults++; // 增加缺页次数
        } else {
            timestamps[index] = ++time; // 如果页面已在内存中，更新访问时间戳
            printf("√ "); // 如果页面在内存中，则输出“√”
        }
    }
    printf("\n总缺页次数：%d\n", page_faults);
    printf("缺页中断率：%.2f%%\n", (page_faults * 100.0) / num_pages); // 计算缺页中断率
}

int main() {
    int pages[MAX_PAGES], num_pages, memory_size = 3; // 页面请求序列和内存块数量

    printf("请输入页面请求序列（空格分隔，结束输入请输入 -1）：");
    num_pages = 0;
    while (1) {
        int page;
        scanf("%d", &page);
        if (page == -1) break; // 输入 -1 表示结束
        pages[num_pages++] = page; // 保存页面请求
    }

    printf("内存块数量：%d\n", memory_size);
    printf("√表示未缺页，N表示缺页但未淘汰页面，其余表示淘汰的页面序列\n");

    // 调用 FIFO 算法
    fifo(pages, num_pages, memory_size);
    // 调用 LRU 算法
    lru(pages, num_pages, memory_size);

    return 0;
}

