import json
import numpy as np
import os


def load_scores(file_path):
    """从 json 文件中提取 EM 和 F1 分数列表"""
    if not os.path.exists(file_path):
        print(f"错误: 找不到文件 {file_path}")
        return None, None

    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    em_scores = []
    f1_scores = []

    for item in data:
        # 提取 eval4qa_results 中的分数
        results = item.get("eval4qa_results", {})
        em_scores.append(results.get("ExactMatch", 0.0))
        f1_scores.append(results.get("F1", 0.0))

    return np.array(em_scores), np.array(f1_scores)


def perform_bootstrap_test(scores_a, scores_b, n_iterations=10000):
    """
    运行 Bootstrap 显著性检验
    H0: 模型 B >= 模型 A (或者两者无差异)
    p-value: 在模拟中，模型 B 表现优于或等于模型 A 的概率
    """
    if len(scores_a) != len(scores_b):
        raise ValueError("两个模型的结果数量不一致，请检查输入文件！")

    n_samples = len(scores_a)
    observed_diff = np.mean(scores_a) - np.mean(scores_b)

    # 记录模型 B 表现优于或等于模型 A 的次数
    count_b_better_or_equal = 0

    print(f"正在进行 {n_iterations} 次迭代计算...")

    for i in range(n_iterations):
        # 有放回地抽取索引
        indices = np.random.choice(n_samples, size=n_samples, replace=True)

        sample_a = scores_a[indices]
        sample_b = scores_b[indices]

        # 计算均值差
        if np.mean(sample_a) - np.mean(sample_b) <= 0:
            count_b_better_or_equal += 1

    p_value = count_b_better_or_equal / n_iterations
    return observed_diff, p_value


def main(path_a, path_b, model_a_name="IGMiRAG", model_b_name="Baseline"):
    print(f"\n{'=' * 50}")
    print(f"正在对比: {model_a_name} vs {model_b_name}")
    print(f"{'=' * 50}")

    # 加载数据
    em_a, f1_a = load_scores(path_a)
    em_b, f1_b = load_scores(path_b)

    if em_a is None or em_b is None:
        return

    # 1. 检验 ExactMatch (EM)
    diff_em, p_em = perform_bootstrap_test(em_a, em_b)

    # 2. 检验 F1
    diff_f1, p_f1 = perform_bootstrap_test(f1_a, f1_b)

    # 打印结果
    print(f"\n--- 统计显著性测试结果 ---")
    print(f"指标 | {model_a_name} 均值 | {model_b_name} 均值 | 差值 | p-value")
    print(
        f"EM   | {np.mean(em_a):.4f} | {np.mean(em_b):.4f} | {diff_em:+.4f} | {p_em:.4f} {'*' if p_em < 0.05 else ''}")
    print(
        f"F1   | {np.mean(f1_a):.4f} | {np.mean(f1_b):.4f} | {diff_f1:+.4f} | {p_f1:.4f} {'*' if p_f1 < 0.05 else ''}")

    if p_em < 0.05 or p_f1 < 0.05:
        print("\n注: * 表示 p < 0.05，结果具有统计学显著性。")
    else:
        print("\n注: 结果不具有显著性差异 (p >= 0.05)。")


if __name__ == "__main__":
    datasets = [
        'popqa',
        'hotpotqa',
        '2wikimultihopqa',
        'musique',
        'mix',
        'pathology'
    ]
    index1 = 3

    # --- 请在此处修改你的文件路径和模型名称 ---
    # FILE_IGMIRAG = f"results/01-main_results/10-IGMiRAG_results/{datasets[index1]}/{datasets[index1]}_eval4qa.json"
    # FILE_NODERAG = f"results/01-main_results/07-NodeRAG_results/{datasets[index1]}_eval4qa.json"

    # 对比 1: IGMiRAG vs NodeRAG
    # main(FILE_IGMIRAG, FILE_NODERAG, "IGMiRAG", "NodeRAG")

    FILE_IGMIRAG = f"results/01-main_results/10-IGMiRAG_results/{datasets[index1]}/{datasets[index1]}_eval4qa.json"
    FILE_NAIVE = f"results/01-main_results/04-NaiveRAG5_results/{datasets[index1]}_eval4qa.json"
    # 对比 2: IGMiRAG vs NaiveRAG_top5
    main(FILE_IGMIRAG, FILE_NAIVE, "IGMiRAG", "NaiveRAG_top5")