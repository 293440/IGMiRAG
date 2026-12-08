from typing import List, Dict, Tuple
from openai import OpenAI
from openai import AsyncOpenAI
from ..llm_config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL

acc_prompt = """
# Task
Providing a question and its correct answer labels, your task is to analyze whether a given answer is correct or not. An answer is treated as correct if the meaning of any label is expressed in the answer. Redundant expression in answer is allowed.

# Question
{question}

# Correct Answer Labels
{labels}

# Answer that Require Judgment
{content}

Is the answer correct or not? You output should only be "Yes" or "No".
"""
sys_prompt = "You are a helpful AI assistant good at question answering and answer scoring."

def llm_model_func(prompt, system_prompt=None, **kwargs) -> str:
    openai_client = OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    response = openai_client.chat.completions.create(
        model=LLM_MODEL, messages=messages, **kwargs
    )
    return response.choices[0].message.content

# F1
# The score is the harmonic mean of precision and recall, and is commonly used to evaluate the degree of match between the predicted answers of the model and the correct answers.
def calculate_Acc_scores(gold_answers: List[List[str]], predicted_answers: List[str], questions: List[str]=None) -> Tuple[Dict[str, float], List[Dict[str, float]]]:
    """
    Calculates the Acc score.

    Args:
        gold_answers (List[List[str]]): List of lists containing ground truth answers.
        predicted_answers (List[str]): List of predicted answers.
        questions (List[str]): List of questions.

    Returns:
        Tuple[Dict[str, float], List[Dict[str, float]]]:
            - A dictionary with the averaged Acc score.
            - A list of dictionaries with Acc scores for each example.
    """
    assert len(gold_answers) == len(predicted_answers), "Length of gold answers and predicted answers should be the same."

    def acc_analyse(content: str) -> float:
        content = content.strip().lower()
        if "yes" in content:
            return 1.0
        elif "no" in content:
            return 0.0
        else:
            print(f"Cannot parse judgement response: {content}")
            return 0.5

    total_acc = 0
    example_eval_results = []
    for question, gold_list, predicted in zip(questions, gold_answers, predicted_answers):
        labels = "\n".join(gold_list)
        prompt = acc_prompt.format(question=question, labels=labels, content=predicted)
        response = llm_model_func(prompt, sys_prompt)
        acc_score = acc_analyse(response)
        example_eval_results.append({"Acc": acc_score})
        total_acc += acc_score

    avg_acc = total_acc / len(gold_answers) if gold_answers else 0.0
    pooled_eval_results = {"Acc": avg_acc}

    return pooled_eval_results, example_eval_results