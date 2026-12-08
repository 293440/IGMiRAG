import json
import numpy as np
import os


def load_scores_aigc(file_path):
    """从 AIGC 格式的 json 文件中提取四个指标的分数列表"""
    if not os.path.exists(file_path):
        print(f"错误: 找不到文件 {file_path}")
        return None

    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    metrics = {
        "Exact Match": [],
        "Recall": [],
        "Precision": [],
        "F1": []
    }

    for item in data:
        results = item.get("eval4aigc_results", {})
        # 注意：JSON 键名中包含空格 "Exact Match"
        metrics["Exact Match"].append(results.get("Exact Match", 0.0))
        metrics["Recall"].append(results.get("Recall", 0.0))
        metrics["Precision"].append(results.get("Precision", 0.0))
        metrics["F1"].append(results.get("F1", 0.0))

    # 转换为 numpy 数组方便计算
    for key in metrics:
        metrics[key] = np.array(metrics[key])

    return metrics


def perform_bootstrap_test(scores_a, scores_b, n_iterations=10000):
    """
    运行 Bootstrap 显著性检验
    p-value: 在模拟中，Baseline (B) 表现优于或等于 IGMiRAG (A) 的概率
    """
    if len(scores_a) != len(scores_b):
        raise ValueError("两个模型的结果数量不一致，请检查输入文件！")

    n_samples = len(scores_a)
    observed_diff = np.mean(scores_a) - np.mean(scores_b)

    count_b_better_or_equal = 0

    for i in range(n_iterations):
        # 有放回抽样
        indices = np.random.choice(n_samples, size=n_samples, replace=True)
        sample_a = scores_a[indices]
        sample_b = scores_b[indices]

        # 统计 Baseline 赢了或平局的情况
        if np.mean(sample_a) - np.mean(sample_b) <= 0:
            count_b_better_or_equal += 1

    p_value = count_b_better_or_equal / n_iterations
    return observed_diff, p_value


def compare_models(path_a, path_b, name_a="IGMiRAG", name_b="Baseline"):
    print(f"\n{'=' * 70}")
    print(f" 正在对比: {name_a} vs {name_b} (AIGC Metrics)")
    print(f"{'=' * 70}")

    metrics_a = load_scores_aigc(path_a)
    metrics_b = load_scores_aigc(path_b)

    if metrics_a is None or metrics_b is None:
        return

    print(f"{'Metric':<15} | {name_a:<8} | {name_b:<8} | {'Diff':<8} | {'p-value'}")
    print("-" * 70)

    for metric_name in ["Exact Match", "Recall", "Precision", "F1"]:
        scores_a = metrics_a[metric_name]
        scores_b = metrics_b[metric_name]

        diff, p_val = perform_bootstrap_test(scores_a, scores_b)

        mean_a = np.mean(scores_a)
        mean_b = np.mean(scores_b)

        # 标记显著性
        sig_star = "*" if p_val < 0.05 else ""
        if p_val < 0.01: sig_star = "**"

        print(f"{metric_name:<15} | {mean_a:.4f}   | {mean_b:.4f}   | {diff:+.4f}  | {p_val:.4f} {sig_star}")

    print("\n注: * p < 0.05, ** p < 0.01")


if __name__ == "__main__":
    datasets = [
        'popqa',
        'hotpotqa',
        '2wikimultihopqa',
        'musique',
        'mix',
        'pathology'
    ]
    index1 = 5

    # # --- 修改文件路径 ---
    # MODEL_A_JSON = f"results/01-main_results/10-IGMiRAG_results/{datasets[index1]}/{datasets[index1]}_eval4aigc.json"
    # MODEL_B_JSON = f"results/01-main_results/07-NodeRAG_results/{datasets[index1]}_eval4aigc.json"
    # compare_models(MODEL_A_JSON, MODEL_B_JSON, "IGMiRAG", "NodeRAG")

    MODEL_A_JSON = f"results/01-main_results/10-IGMiRAG_results/{datasets[index1]}/{datasets[index1]}_eval4aigc.json"
    MODEL_B_JSON = f"results/01-main_results/04-NaiveRAG5_results/{datasets[index1]}_eval4aigc.json"

    # 运行对比
    compare_models(MODEL_A_JSON, MODEL_B_JSON, "IGMiRAG", "NaiveRAG5")