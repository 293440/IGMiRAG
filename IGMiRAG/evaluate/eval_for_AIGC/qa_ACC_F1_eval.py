import asyncio
import json
import os
import re
from typing import List, Dict, Tuple
from openai import AsyncOpenAI
from tqdm.asyncio import tqdm_asyncio

from ..llm_config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL
from ..utils.load_dataset_utills import current_dir

def always_get_an_event_loop() -> asyncio.AbstractEventLoop:
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop

score_prompt = """
# Task
Providing a question and its reference answer, your task is to assess the quality of the given answers.

-Commonalities identification-
First, analyze the similarities between the given answer and the reference answer, and summarize these commonalities into several key points.

-Score-
The assess is conducted from three perspectives: 
- **Exact Match** -
Based on the reference answer, conduct a comprehensive evaluation of the given answer from the following two aspects:
1. The correctness of key information (whether the facts, data, and conclusions are consistent);
2. The completeness of the overall content (whether it covers all the required points as stipulated in the question);
The two aspects are combined to obtain the final score of "to what extent can the question be accurately answered" - those with correct and complete information receive a higher score, while those with factual errors or missing points receive a lower score.
Level   | score range | description
Level 1 | 0-20 | The answer has serious errors and is extremely incomplete, its core facts, data, or conclusions contradict the reference answer, and it omits most essential points; it can hardly answer the question accurately. Inconsistent; basically does not match the reference answer, and is unable to answer the question.
Level 2 | 20-40 | The answer has obvious errors and is incomplete; some of its core points do not match the reference answer, and it lacks multiple important pieces of information; the degree of matching with the reference answer and overall accuracy is low, and it can mislead readers.
Level 3 | 40-60 | The answer is generally correct but incomplete; its main facts, data, and conclusions are consistent with the reference answer, but there are some minor errors and a few essential points are missing. The facts are correct, but there are still some data, details, or conclusions that do not match the correct answer.
Level 4 | 60-80 | The answer is basically correct and relatively complete; its majority of facts, data, and conclusions are consistent with the reference answer, and only a few details or expressions have minor deviations, with very few missing points; it is matched closely with the reference answer and can accurately answer the question..
Level 5 | 80-100 | The answer is completely correct and complete: all core facts, data, and conclusions are consistent with the reference answer, there are no factual errors, and it covers all the required points of the question; it is matched completely with the reference answer so that can be regarded as the benchmark for an accurate answer to the question..

- **Recall** -
Measure the degree of information coverage of the given answer relative to the reference answer; the more comprehensive the coverage, the higher the score; the more omissions, the lower the score.
Level   | score range | description
Level 1 | 0-20 | The given answer fails to cover any key facts, entities or conclusions of the reference answer; a large amount of core information is missing.
Level 2 | 20-40 | The given answer only touches upon a few marginal details of the reference answer; the main facts and key arguments are still largely omitted.
Level 3 | 40-60 | The given answer covers the main part of the reference answer, but there are still significant core facts, details or sub-arguments missing or omitted.
Level 4 | 60-80 | The given answer covers the majority of the key information and core arguments of the reference answer, with only a few minor details or sub-arguments missing.
Level 5 | 80-100 | The given answer fully covers all the key facts, entities, logical chains and details of the reference answer, without any substantive omissions.

- **Precision** -
Measures the degree of consistency between the given answer and the reference answer in terms of semantics, facts, and details; the higher the similarity and fewer the interfering factors, the higher the score; the greater the contrast and the more redundant or incorrect elements, the lower the score.
Level 1 | 0-20 | The given answer has almost no intersection with the reference answer, contains a large number of factual errors, opposite statements, or irrelevant noise, and can be regarded as irrelevant to the question.
Level 2 | 20-40 | The given answer shares only a few common points with the reference answer, but the core facts, key entities, or conclusions significantly differ from those of the reference answer.
Level 3 | 40-60 | The given main framework or some key information of the answer is consistent with the reference answer, but there are still obvious factual deviations, omissions, or redundant details.
Level 4 | 60-80 | The majority of the key facts, entities, logic of the given answer closely match those of the reference answer, with only a few details or expressions having slight differences or redundancies.
Level 5 | 80-100 | The given answer is almost one-to-one corresponding to the reference answer in terms of facts, entities, logic, and details; synonyms can be used, and there is no additional noise or contradictions.

# Question
{query}

# Reference Answer
{gold_answer}

# Answer that Require Judgment
{pre_answer}
Evaluate the answer using the criteria above: You need to provide the level and explanation for the answer according to the indicator descriptions, and then give the score within the rating range of that level.
Output your evaluation in the following JSON format:
{{
    "Commonalities":"The common contents between the given answer and the reference answer obtained through analysis"
    "Exact Match": {{
        "Explanation": "Provide explanation here"
        "Level": "A level range 1 to 5"  # This should be a single number, not a range
        "Score": "A value range 0 to 100"  # This should be a single float number that is precise to two decimal places, not a range
    }},
    "Recall": {{
        "Explanation": "Provide explanation here"
        "Level": "A level range 1 to 5"  # This should be a single number, not a range
        "Score": "A value range 0 to 100"  # This should be a single float number that is precise to two decimal places, not a range
    }},
    "Precision": {{
        "Explanation": "Provide explanation here"
        "Level": "A level range 1 to 5"  # This should be a single number, not a range
        "Score": "A value range 0 to 100"  # This should be a single float number that is precise to two decimal places, not a range
    }},
}}
"""


async def exam_by_scoring(queries, gold_answers, pre_answers):
    sys_prompt = "You are a helpful AI assistant good at question answering and answer scoring."
    prompts = []
    for i in range(len(queries)):
        prompt = score_prompt.format(
            query=queries[i], gold_answer=gold_answers[i], pre_answer=pre_answers[i]
        )
        prompts.append(prompt)
    tasks = [
        llm_model_func(prompt, sys_prompt)
        for prompt in prompts
    ]
    responses = await tqdm_asyncio.gather(*tasks, desc=f"Evaluating answers")
    print(f"{len(responses)} responses evaluated.\n")
    return responses

async def llm_model_func(prompt, system_prompt=None, **kwargs) -> str:
    openai_client = AsyncOpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    response = await openai_client.chat.completions.create(
        model=LLM_MODEL, messages=messages, **kwargs
    )
    return response.choices[0].message.content

def fetch_scoring_results(response):
    scores = re.findall(r'"Score":\s*(?:"?(\d+)"?)', response)
    for i, score in enumerate(scores):
        scores[i] = float(score)
    scores_dict = {
        "Exact Match": scores[0]/100,
        "Recall": scores[1]/100,
        "Precision": scores[2]/100,
    }
    recall = scores[1]/100
    precision = scores[2]/100
    if recall == 0 or precision == 0:
        print(scores[0]/100, recall, precision)
        recall, precision = 0.0001, 0.0001
    scores_dict['F1'] = 2 * (precision * recall) / (precision + recall)
    return scores_dict


current_file_path = os.path.abspath(__file__)
current_dir = os.path.dirname(current_file_path)

def calculate_Acc_F1_scores(gold_answers: List[str], predicted_answers: List[str], questions: List[str]=None, dataset:str = "_unknown") -> Tuple[Dict[str, float], List[Dict[str, float]]]:
    """
    Calculates the Acc and F1 score.

    Args:
        gold_answers (List[str]): List of ground truth answers.
        predicted_answers (List[str]): List of predicted answers.
        questions (List[str]): List of questions.

    Returns:
        Tuple[Dict[str, float], List[Dict[str, float]]]:
            - A dictionary with the averaged Acc and F1 score.
            - A list of dictionaries with Acc scores for each example.
    """
    assert len(gold_answers) == len(predicted_answers), "Length of gold answers and predicted answers should be the same."
    loop = always_get_an_event_loop()
    responses = loop.run_until_complete(
        exam_by_scoring(questions, gold_answers, predicted_answers)
    )

    prefix = os.path.join(current_dir, f"../reproduce/dataset_textbook/{dataset}_qa")
    if not os.path.exists(prefix):
        os.makedirs(prefix, exist_ok=True)
    output_file_path = os.path.join(prefix, f'{dataset}_score_responses.json')
    with open(output_file_path, "w", encoding="utf-8") as f:
        json.dump(responses, f, indent=4)

    total_acc = 0
    total_recall = 0
    total_precision = 0
    total_f1 = 0
    example_eval_results = []

    for response in responses:
        scores = fetch_scoring_results(response)
        total_acc += scores["Exact Match"]
        total_recall += scores["Recall"]
        total_precision += scores["Precision"]
        total_f1 += scores["F1"]
        example_eval_results.append(scores)

    avg_acc = total_acc / len(gold_answers) if gold_answers else 0.0
    avg_recall = total_recall / len(gold_answers) if gold_answers else 0.0
    avg_precision = total_precision / len(gold_answers) if gold_answers else 0.0
    avg_f1 = total_f1 / len(gold_answers) if gold_answers else 0.0
    pooled_eval_results = {
        "EM": avg_acc,
        "Recall": avg_recall,
        "Precision": avg_precision,
        "F1": avg_f1
    }

    return pooled_eval_results, example_eval_results