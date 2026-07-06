# 第12章：贪心算法

## 前置知识检查

> 在开始本章之前，确保你已经理解了：
> - [第10章：动态规划的最优子结构](chapter-10-dynamic-programming.md) — 贪心和 DP 都依赖最优子结构
> - [第6章：堆与优先队列](chapter-06-heaps-and-amortized.md) — Huffman 树用优先队列构建
> - 排序的基本概念

## 本章目标

读完本章你会：
- 判别一个问题是否适合贪心策略——贪心选择性质 + 最优子结构
- 手写活动选择、Huffman 编码、区间调度等经典贪心
- 精确解释为什么贪心在某些问题上给出最优解，而在另一些问题上失效
- 建立贪心 vs DP 的决策框架

---

## 知识讲解

### 从一个生活例子开始

你有一个背包，容量 15kg。以下物品可选：

| 物品 | 重量 | 价值 | 价值/重量 |
|------|------|------|-----------|
| A | 10kg | 60元 | 6 元/kg |
| B | 5kg | 25元 | 5 元/kg |
| C | 8kg | 48元 | 6 元/kg |

**贪心 A（选最贵的）：** 选 A(60) → 剩 5kg → 选 B(25) → 总价值 85。可用重量 15kg = 10+5，恰好全用，似乎很好。

**贪心 B（选性价比最高的）：** 选 A(6元/kg) → 剩 5kg → 选 B(5元/kg) → 总价值 85。结果一样。

但如果物品变成：

| 物品 | 重量 | 价值 | 价值/重量 |
|------|------|------|-----------|
| X | 10kg | 50元 | 5 元/kg |
| Y | 6kg | 36元 | 6 元/kg |
| Z | 5kg | 25元 | 5 元/kg |

贪心选性价比最高的 Y → 剩 9kg → 选 Y 不能重复 → ... → 36+25=61。但最优解是 X+Z=75！

**贪心在这个背包问题上失败了。** 因为贪心做了不可逆的选择（选了 Y），封锁了更优的组合。这就是贪心 vs DP 的边界：**有些决策需要"向后看"，只看局部最优是不够的。**

### 工作原理

#### 12.1 贪心选择性质

贪心算法正确性的充要条件：**存在一个最优解，包含当前的贪心选择。**

证明贪心选择性质的标准框架：
1. 假设某个最优解 OPT 不包含贪心选择 g
2. 将 OPT 修改为包含 g，而不降低其价值
3. 因此存在一个包含 g 的最优解
4. 递归应用 → 贪心策略最优

**活动选择问题是证明的经典案例：**

> n 个活动，每个有开始时间 s_i 和结束时间 f_i。选最多的互不相交活动。

贪心策略：**每次选结束时间最早的活动。**

**证明（剪贴法）：**
- 假设 OPT 的最早结束活动不是贪心选的（贪心选了 g，OPT 选了 o）
- f(g) ≤ f(o)（因为贪心选最早结束的）
- 把 OPT 中的 o 替换成 g → 新的解仍然有效（g 不晚于 o 结束，不会冲突）
- 活动数相同 → 替换后的解依然最优
- ∎

#### 12.2 Huffman 编码

**问题：** 给定字符频率表，构造最优前缀码，使得编码后总长度最短。

**贪心策略：** 每次取两个频率最低的节点，合并为新节点（频率 = 两者之和），重复直到只剩一棵树。

```
示例：a:45, b:13, c:12, d:16, e:9, f:5

1. 取 f(5) + e(9) = 14  → 新节点
2. 取 c(12) + b(13) = 25
3. 取 14 + d(16) = 30
4. 取 25 + 30 = 55
5. 取 a(45) + 55 = 100

结果编码：
a: 0          (1 bit)
c: 100        (3 bits)
b: 101        (3 bits)
f: 1100       (4 bits)
e: 1101       (4 bits)
d: 111        (3 bits)

总长度 = 45×1 + 12×3 + 13×3 + 5×4 + 9×4 + 16×3 = 224 bits
```

**Huffman 编码的最优性证明用到了贪心选择性质 + 最优子结构：** 最小频率的两个字符在最优解中一定是深度最大的叶子（否则交换它们和更深的叶子，总代价不会增加）。

#### 12.3 贪心 vs DP 决策框架

| 特征 | 适合 DP | 适合贪心 |
|------|---------|----------|
| 子问题最优能否组合 | ✅ 能 | ✅ 能 |
| 贪心选择是否安全 | ❌ 不确定 | ✅ 可证明 |
| 是否需要"后悔" | ✅ 可能需要回头 | ❌ 无需后悔 |
| 典型问题 | 背包、编辑距离、LCS | 活动选择、Huffman、最小生成树 |

**面试中判别贪心的方法：**
1. 暴力/DP 的递推中有没有一种选择永远是"最优"的？
2. 如果有，尝试证明"交换论证"
3. 如果证明失败——很可能贪心不成立，用 DP

> **常见的贪心成立条件：** 问题具有**拟阵（Matroid）**结构——如最小生成树（Kruskal 算法）。拟阵的精确定义涉及"独立集"的概念，简单来说：如果一个问题的可行解集合满足遗传性和交换性，贪心策略就成立。最小生成树就是一个经典例子——我们会在图算法章节看到它的具体实现。

---

## 代码实战

### `include/algo/greedy.h`

```cpp
#ifndef ALGO_GREEDY_H_
#define ALGO_GREEDY_H_

#include <cstdint>
#include <queue>
#include <string>
#include <unordered_map>
#include <vector>

namespace algo {

// ========== 活动选择 ==========
struct Activity {
  int start;
  int finish;
};

// 返回最大可选活动数，O(n log n) — 瓶颈在排序
int MaxActivities(std::vector<Activity> activities);

// ========== Huffman 编码 ==========
struct HuffmanResult {
  std::unordered_map<char, std::string> codes;  // 字符 → 编码
  std::string Encode(const std::string& text) const;
  std::string Decode(const std::string& encoded) const;
};

// 根据文本构建 Huffman 树并返回编码
HuffmanResult BuildHuffmanCodes(const std::string& text);

}  // namespace algo

#endif  // ALGO_GREEDY_H_
```

### `include/algo/greedy_impl.h`（核心实现）

```cpp
namespace algo {

inline int MaxActivities(std::vector<Activity> activities) {
  if (activities.empty()) return 0;

  // 贪心：按结束时间排序
  std::sort(activities.begin(), activities.end(),
            [](const Activity& a, const Activity& b) {
              return a.finish < b.finish;
            });

  int count = 1;
  int last_finish = activities[0].finish;
  for (std::size_t i = 1; i < activities.size(); ++i) {
    if (activities[i].start >= last_finish) {  // 不冲突
      ++count;
      last_finish = activities[i].finish;
    }
  }
  return count;
}

inline HuffmanResult BuildHuffmanCodes(const std::string& text) {
  // 1. 统计频率
  std::unordered_map<char, int> freq;
  for (char c : text) ++freq[c];

  // 2. 优先队列建树
  using NodePtr = std::shared_ptr<struct HuffmanNode>;
  struct HuffmanNode {
    char ch = '\0';
    int freq = 0;
    NodePtr left;
    NodePtr right;
  };

  auto cmp = [](const NodePtr& a, const NodePtr& b) {
    return a->freq > b->freq;  // 最小堆
  };
  std::priority_queue<NodePtr, std::vector<NodePtr>, decltype(cmp)> pq(cmp);

  for (auto& [ch, f] : freq) {
    pq.push(std::make_shared<HuffmanNode>(ch, f));
  }

  // 3. 合并直到只剩一棵树
  while (pq.size() > 1) {
    auto left = pq.top(); pq.pop();
    auto right = pq.top(); pq.pop();
    auto parent = std::make_shared<HuffmanNode>('\0', left->freq + right->freq);
    parent->left = left;
    parent->right = right;
    pq.push(parent);
  }

  // 4. DFS 生成编码
  HuffmanResult result;
  if (pq.empty()) return result;

  std::function<void(const NodePtr&, const std::string&)> traverse =
      [&](const NodePtr& node, const std::string& code) {
        if (!node) return;
        if (!node->left && !node->right) {  // 叶子
          result.codes[node->ch] = code;
        }
        traverse(node->left, code + "0");
        traverse(node->right, code + "1");
      };

  traverse(pq.top(), "");
  return result;
}

inline std::string HuffmanResult::Encode(const std::string& text) const {
  std::string result;
  for (char c : text) result += codes.at(c);
  return result;
}

}  // namespace algo
```

---

## 试试看

**1. 活动选择的证明：** 验证以下贪心策略是否正确：每次选**开始最早**的活动；每次选**持续时间最短**的活动。找到反例。

<details>
<summary>参考思路</summary>

- 开始最早：[0,10], [1,2], [2,3] → 贪心选 [0,10]，占满全天，只能选 1 个 → 最优是 2 个
- 时间最短：[0,5], [4,8], [7,10] → 贪心选 [4,8]（最短），剩头尾两段各只能选一个 → 最优 2 个？实际上 [0,5] + [7,10] 也是 2 个，没反例。试试 [0,2], [1,3], [3,5] → 贪心选 [0,2]+[3,5] = 2，最优 2。再试 [0,3], [2,5], [4,7] → 贪心选 [2,5]，[0,3] 和 [4,7] 都冲突 = 1，最优 [0,3]+[4,7]=2。反例找到。

</details>

**2. 贪心失败案例：** 硬币找零问题。硬币面额 {1, 3, 4}，找零 6。贪心（每次取最大面额）→ 4+1+1=3 枚。最优解是 3+3=2 枚。为什么贪心失败了？什么时候贪心成立？

<details>
<summary>参考思路</summary>

当硬币面额是"规范"的（如大多数货币 1,5,10,25 是 5 的倍数链），贪心成立。一般情况需要 DP。

</details>

**3. Huffman 树的深度性质：** 在 Huffman 树中，为什么频率最低的两个字符一定是最深的叶子？如果它们不是最深的，能用交换论证证明矛盾吗？

---

## 常见问题

**Q1: 什么时候用贪心，什么时候用 DP？**

先用小例子测试贪心策略（手动或用 brute-force 验证正确性）。如果小例子正确，尝试构造交换论证证明。如果找不到证明或反例——倾向于 DP。面试中的安全策略：先提 DP 解法（保证正确），再谈贪心优化（如果成立）。

**Q2: Huffman 编码是最优的，为什么现实中还有 LZW、LZ77 等？**

Huffman 是**最优前缀码**，但它假设字符独立分布。LZ 系列压缩的是字符间的**相关性**——重复出现的模式和字典——这是 Huffman 无法利用的结构。现代压缩工具（gzip, zstd）通常先用 LZ 消除重复，再用 Huffman 做熵编码。

**Q3: 贪心算法的证明在面试中重要吗？**

重要，但不同公司要求不同。Google 面试中，如果给出贪心解，面试官通常会问"为什么贪心成立？"——需要用交换论证或拟阵性质给出非形式化的证明。只说"直觉上应该选最早结束的"是不够的。

---

## 章节练习

### ⭐ 基础

实现 **Fractional Knapsack**（分数背包）——可以拿物品的一部分。贪心策略：按价值/重量比排序，从最高的开始拿。为什么 0/1 背包不能用贪心但分数背包可以？

### ⭐⭐ 进阶

实现 **区间调度最大化**——n 个任务，每个有 deadline 和 profit。每个任务耗时 1 单位。选一个任务子集使总 profit 最大。贪心：按 profit 降序，尽量安排在最后可能的 slot。要求 O(n log n)。提示：用并查集快速找可用的空闲 slot。

### ⭐⭐⭐ 挑战

证明：Huffman 编码是最优前缀码。用**交换论证**：假设存在比 Huffman 更优的树 T'。在 T' 中找到频率最低的两个叶子 a,b，证明它们的深度不小于 Huffman 中 a,b 的深度，否则交换使总代价不增。通过归纳法完成证明。

---

## 本章小结

1. 贪心正确的充要条件：**贪心选择性质**——存在一个最优解包含贪心选择
2. 交换论证是证明贪心选择性质的标准方法
3. 活动选择用"最早结束"贪心，证明：替换不增加冲突
4. Huffman 每次合并频率最小的两个节点，最优性由交换论证 + 归纳法保证
5. 贪心 vs DP：小例验证 + 交换论证尝试 → 如果贪心不成立，用 DP

---

## 关键术语

| 术语 | 释义 |
|------|------|
| **贪心选择性质** | 局部最优选择能导致全局最优解的性质 |
| **交换论证** | 证明贪心最优性的标准技术：将假设的最优解修改为包含贪心选择而不降低解质量 |
| **前缀码** | 任何字符的编码都不是另一字符编码的前缀——保证解码唯一性 |
| **Huffman 树** | 一种带权路径长度最短的二叉树，用于构建最优前缀码 |

## 下章预告

算法设计范式全覆盖。接下来进入本教程最核心的模块之一——**图算法**。第 13 章《图算法(上)——遍历与最短路径》将带你从 BFS/DFS 的底层直觉出发，到 Dijkstra、Bellman-Ford、Floyd-Warshall 的完整决策树。Google 面试中 25% 的题目都与图有关。
