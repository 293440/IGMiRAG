import json
import random
import os

# Extract the correct answer
def get_gold_answers(samples):
    gold_answers = []
    for sample_idx in range(len(samples)):
        gold_ans = None
        sample = samples[sample_idx]

        if 'answer' in sample or 'gold_ans' in sample: # musique, hotpotqa, 2wiki
            gold_ans = sample['answer'] if 'answer' in sample else sample['gold_ans']
        elif 'possible_answers' in sample:
            answer_list = json.loads(sample['possible_answers'])
            gold_ans = answer_list
        elif 'reference' in sample:
            gold_ans = sample['reference']
        elif 'obj' in sample:
            gold_ans = set(
                [sample['obj']] + [sample['possible_answers']] + [sample['o_wiki_title']] + [sample['o_aliases']])
            gold_ans = list(gold_ans)
        assert gold_ans is not None
        if isinstance(gold_ans, str):
            gold_ans = [gold_ans]
        assert isinstance(gold_ans, list)
        gold_ans = set(gold_ans)
        if 'answer_aliases' in sample:
            gold_ans.update(sample['answer_aliases']) # for musique
        gold_answers.append(gold_ans)
    return gold_answers
# ----------------------------------------------------------------------------------------------------------------------
# Randomly extract num=length samples.
def random_samples(samples, length:int = 100, seed=77):
    if length > len(samples):
        raise ValueError("The number of extracted samples must not exceed the total number of original samples!!!")
    random.seed(seed)
    return random.sample(samples, length)


# ----------------------------------------------------------------------------------------------------------------------
current_file_path = os.path.abspath(__file__)
current_dir = os.path.dirname(current_file_path)

# Download the question-answer pairs used for eval4qa
def get_qa_list(dataset:str=None, length:int = 1000):
    if dataset in ['popqa', 'musique', 'hotpotqa', '2wikimultihopqa']:
        # Download the question-and-answer set for evaluation
        dataset_path = os.path.join(current_dir, f'../reproduce/dataset_multihop/{dataset}.json')
        with open(dataset_path, "r", encoding="utf-8-sig") as stream:
            samples = json.load(stream)
        # Download the question-and-answer set for evaluation
        samples = random_samples(samples, length)
        all_queries = [s['question'] for s in samples]
        gold_answers = get_gold_answers(samples)
        return samples, all_queries, gold_answers
    else:
        raise 'The dataset is not supported'

# Download the self-made question-answer pairs for eval4aigc
def get_aigc_list(dataset:str=None, length:int = 1000):
    if dataset in ['mix', 'pathology']:
        samples = []
        for stage in [1, 2, 3]:
            dataset_path = os.path.join(current_dir, f'../reproduce/dataset_textbook/{dataset}_qa/{stage}_stage.json')
            if os.path.exists(dataset_path):
                with open(dataset_path, "r", encoding="utf-8-sig") as stream:
                    stage_samples = json.load(stream)
                samples.extend(stage_samples)
        samples_length = len(samples)
        if length > samples_length:
            print(f'-* The length of dataset is shorter than the length of samples! *-\n-* Now the length of samples is {samples_length} *-')
            length = samples_length
        samples = random_samples(samples, length)
        all_queries = [s['question'] for s in samples]
        gold_answers = [s['answer'] for s in samples]
        return samples, all_queries, gold_answers
    else:
        raise 'The dataset is not supported'
