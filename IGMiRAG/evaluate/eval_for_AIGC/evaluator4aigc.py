import json
import os

from IGMiRAG.evaluate.eval_for_AIGC.qa_ACC_F1_eval import calculate_Acc_F1_scores
from IGMiRAG.evaluate.utils.load_dataset_utills import get_aigc_list

class Evaluator4aigc():

    def __init__(self, config = None, query_param = None, indices:int = 0, sample_size:int = 100):
        self.config = config
        self.query_param = query_param
        self.dataset = self.query_param.eval_param.dataset
        self.sample_size = sample_size
        self.samples, self.all_queries, self.gold_answers = self.load_dataset()
        self.indices = indices

    def load_dataset(self):
        return get_aigc_list(self.dataset, self.sample_size)

    def get_eval_results(self, results_list:list[str]):

        pre_answers = results_list

        avg_results, all_results = calculate_Acc_F1_scores(self.gold_answers, pre_answers, self.all_queries, self.dataset)

        self.save_eval_results(pre_answers, avg_results, all_results)
        return avg_results

    def save_eval_results(self, pre_answers:list[str], avg_results:dict, all_results:list[dict]):

        path_param = self.query_param.path_param
        save_path = path_param.save_path
        save_path = save_path if save_path is not None else self.query_param.query_name
        base_dir = os.path.join(self.config.eval4AIGC, save_path)
        if not os.path.exists(base_dir):
            os.makedirs(base_dir, exist_ok=True)
        eval_save_path = f"{base_dir}/{self.dataset}_eval4aigc_{self.indices}.json"

        # query | golden_answer | predict_answer | Individual score for each item | Overall average score | JSON format
        save_data = []
        for i in range(len(all_results)):
            item = {'query': self.all_queries[i]}
            item.update({'gold_answer': self.gold_answers[i]})
            item.update({'predict_answer': pre_answers[i]})
            item.update({'eval4aigc_results': all_results[i]})
            save_data.append(item)
        save_data.append({'avg_results': avg_results})

        with open(eval_save_path, "w", encoding="utf-8") as f:
            json.dump(save_data, f, ensure_ascii=False, indent=4)
        self.indices += 1






