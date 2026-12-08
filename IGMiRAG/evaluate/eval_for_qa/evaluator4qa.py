import json
import os

from IGMiRAG.evaluate.eval_for_qa.qa_Acc_eval import calculate_Acc_scores
from IGMiRAG.evaluate.eval_for_qa.qa_EM_F1_eval import calculate_EM_scores, calculate_F1_scores
from IGMiRAG.evaluate.utils.load_dataset_utills import get_qa_list

evalFunc_dict = {
    'EM': calculate_EM_scores,
    'F1': calculate_F1_scores,
    'Acc': calculate_Acc_scores
}

eval_criterion = ['EM', 'F1', 'Acc']

class Evaluator4qa():

    def __init__(self, config = None, query_param = None, indices:int = 0, sample_size:int = 1000):
        self.config = config
        self.query_param = query_param
        self.dataset = self.query_param.eval_param.dataset
        self.sample_size = sample_size
        self.samples, self.all_queries, self.gold_answers = self.load_dataset()
        self.eval_metric = self.query_param.eval_param.metric
        self.indices = indices

    def load_dataset(self):
        return get_qa_list(self.dataset, self.sample_size)

    # Obtain the list of evaluation functions
    def get_evalFunc(self):
        evalFunc = []
        if self.eval_metric == 'all':
            evalFunc = [evalFunc_dict[eval] for eval in eval_criterion]
        else:
            for eval in self.eval_metric:
                if eval in eval_criterion:
                    evalFunc.append(evalFunc_dict[eval])
        return evalFunc

    def get_eval_results(self, results_list:list[str]):
        # Input the list of predicted answers, and first extract the answers.
        pre_answers = self.results_trans(results_list)
        # Obtain the average score of all answers, as well as the score for each answer
        evalFunc_list = self.get_evalFunc()
        avg_results = {}
        all_results = None
        for evalFunc in evalFunc_list:
            avg, all = evalFunc(self.gold_answers, pre_answers, self.all_queries)
            avg_results.update(avg) # Update the average evaluation result dictionary
            if all_results is None:
                all_results = all # Update the list of evaluation results for each item: [{metric: x.xx}]
            else:
                for res, all_res in zip(all, all_results):
                    all_res.update(res)
        # Save the answer, score, and the entire download.
        self.save_eval_results(pre_answers, avg_results, all_results)
        return avg_results

    def results_trans(self, results_list:list[str]):
        pre_answers = results_list
        for id, result in enumerate(results_list):
            try:
                pred_ans = result.split('Answer:')[1].strip()
                pred_ans = pred_ans.strip('.')
                pre_answers[id]  = pred_ans
            except Exception as e:
                print(f"Error in parsing the answer from the raw LLM QA inference response: {str(e)}!")
                pre_answers[id] = 'Extraction Error'
        return pre_answers

    def save_eval_results(self, pre_answers:list[str], avg_results:dict, all_results:list[dict]):
        path_param = self.query_param.path_param
        save_path = path_param.save_path
        save_path = save_path if save_path is not None else self.query_param.query_name
        base_dir = os.path.join(self.config.eval4qa, save_path)
        if not os.path.exists(base_dir):
            os.makedirs(base_dir, exist_ok=True)
        eval_save_path = f"{base_dir}/{self.dataset}_eval4qa_{self.indices}.json"
        # query | golden_answer | predict_answer | Individual score for each item | Overall average score | JSON format
        save_data = []
        for i in range(len(all_results)):
            item = {'query': self.all_queries[i]}
            item.update({'gold_answer': list(self.gold_answers[i])})
            item.update({'predict_answer': pre_answers[i]})
            item.update({'eval4qa_results': all_results[i]})
            save_data.append(item)
        save_data.append({'avg_results': avg_results})
        with open(eval_save_path, "w", encoding="utf-8") as f:
            json.dump(save_data, f, ensure_ascii=False, indent=4)
        self.indices += 1






