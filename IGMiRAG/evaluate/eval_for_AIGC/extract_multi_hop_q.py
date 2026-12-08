import asyncio
import os
import re
import sys
import json
import time

import requests
import tiktoken
import numpy as np
from tqdm import tqdm
from pathlib import Path
from openai import OpenAI, AsyncOpenAI
from tqdm.asyncio import tqdm_asyncio
from pydantic import BaseModel

sys.path.append(str(Path(__file__).resolve().parent.parent))

from IGMiRAG.evaluate.llm_config import LLM_API_KEY, LLM_BASE_URL

class qa_extract(BaseModel):
    Question:str
    Answer:str

# suggest using more powerful LLMs to extract questions like gpt-4o
# LLM_MODEL = "gpt-4o"
LLM_MODEL = "gpt-4o-mini"

def always_get_an_event_loop() -> asyncio.AbstractEventLoop:
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop

async def llm_model_func(prompt, system_prompt=None, **kwargs) -> str:
    openai_client = AsyncOpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    response = await openai_client.beta.chat.completions.parse(
        model=LLM_MODEL, messages=messages, **kwargs
    )
    return response

async def extract_one(idx: int, big_chunks: list[str], stage: int) -> tuple[dict, str] | None:
    context = "".join(big_chunks)
    prompt = question_prompt[stage].format(context=context)
    while True:
        try:
            response = await llm_model_func(prompt, response_format=qa_extract)
            json_response = response.choices[0].message.parsed.model_dump_json()
            data = json.loads(json_response)
            question, answer = data["Question"], data["Answer"]
        except:
            question = None
            answer = None
            print('Retrying to extract question and answer')
        if question and answer:
            break
    return {"question": question, "answer": answer}, context

async def async_extract_stage(stage: int, max_cnt: int) -> tuple[list[dict], list[str]]:

    with open(f"../reproduce/dataset_textbook/{data_name}_unique_contexts.json", encoding="utf-8") as f:
        unique_contexts = json.load(f)
    max_idx = max(len(unique_contexts) - len_big_chunks - 1, 1)

    # Randomly select max_cnt non-overlapping indices
    indices = [np.random.randint(0, max_idx) for _ in range(max_cnt)]
    tasks = [
        extract_one(idx, unique_contexts[idx: idx + len_big_chunks], stage)
        for idx in indices
    ]

    results = await tqdm_asyncio.gather(*tasks, desc=f"Async extracting {stage}-stage QA")
    qa_list, ref_list = [], []
    for res in results:
        if res:
            qa_list.append(res[0])
            ref_list.append(res[1])
    return qa_list, ref_list


question_prompt = {
    # one-stage question
    1: """
            You are a professional teacher, and you are now asked to design a question that meets the requirements based on the reference.
            ################
            -Reference-
            Given the following fragment of a data set:
            {context}
            ################
            -Requirements-
            1. This question should be of the question-and-answer (QA) type, and a precise and comprehensive answer is required.
            2. This question mainly tests the details of the information and knowledge in the reference. Avoid general and macro question.
            3. The question must not include any conjunctions such as "specifically", "particularly", "and", "or", "and how", "and what" or similar phrases that imply additional inquiries.
            4. The question must focus on a single aspect or detail from the reference, avoiding the combination of multiple inquiries.
            5. Please design question from the professional perspective and domain factors covered by the reference.
            6. This question need to be meaningful and difficult, avoiding overly simplistic inquiries.
            7. This question should be based on the complete context, so that the respondent knows what you are asking and doesn't get confused.
            8. State the question directly in a single sentence, without statements like "How in this reference?" or "What about this data set?" or "as described in the reference."
            9. The answer of the question should consist of one or two paragraphs, with a word count ranging from 450 to 500 words; it should contain sufficient contextual information and provide a detailed and thorough explanation of the question
            ################
            -Output-
            Question: ...,
            Answer: ...
        """,
    # two-stage question
    2: """
            You are a professional teacher, and your task is to design a single question that contains two interconnected sub-questions, 
            demonstrating a progressive relationship based on the reference.
            ################
            -Reference-
            Given the following fragment of a data set:
            {context}
            ################
            -Requirements-
            1. This question should be of the question-and-answer (QA) type, and a precise and comprehensive answer is required.
            2. The question must include two sub-questions connected by transitional phrases such as "and" or "specifically", indicating progression.
            3. Focus on testing the details of the information and knowledge in the reference. Avoid general and macro questions.
            4. Design the question from a professional perspective, considering the domain factors covered by the reference.
            5. Ensure the question is meaningful and challenging, avoiding trivial inquiries.
            6. The question should be based on the complete context, ensuring clarity for the respondent.
            7. State the question directly in a single sentence, without introductory phrases like "How in this reference?" or "What about this data set?".
            8. The answer of the question should consist of one or two paragraphs, with a word count ranging from 500 to 550 words; it should contain sufficient contextual information and provide a detailed and thorough explanation of the question
            ################
            -Output-
            Question: ...,
            Answer: ...
        """,
    # three-stage question
    3: """
            You are a professional teacher, and your task is to design a single question that contains three interconnected sub-questions, 
            demonstrating a progressive relationship based on the reference.
            ################
            -Reference-
            Given the following fragment of a data set:
            {context}
            ################
            -Requirements-
            1. This question should be of the question-and-answer (QA) type, and a precise and comprehensive answer is required.
            2. The question must include three sub-questions connected by transitional phrases such as "and" or "specifically", indicating progression.
            3. Focus on testing the details of the information and knowledge in the reference. Avoid general and macro questions.
            4. Design the question from a professional perspective, considering the domain factors covered by the reference.
            5. Ensure the question is meaningful and challenging, avoiding trivial inquiries.
            6. The question should be based on the complete context, ensuring clarity for the respondent.
            7. State the question directly in a single sentence, without introductory phrases like "How in this reference?" or "What about this data set?".
            8. The answer of the question should consist of one or two paragraphs, with a word count ranging from 550 to 600 words; it should contain sufficient contextual information and provide a detailed and thorough explanation of the question
            ################
            -Output-
            Question: ...,
            Answer: ...
        """,
}

def get_time(begin_time, end_time):
    time_gone = end_time - begin_time
    hours = int(time_gone // 3600)
    minutes = int((time_gone % 3600) // 60)
    seconds = int(time_gone % 60)
    return hours, minutes, seconds

if __name__ == "__main__":
    # mix and pathology
    # data_name = "mix"
    data_name = "pathology"
    # number of question stages to extract, which can be 1, 2, or 3
    len_big_chunks = 120
    max_cnt = 100

    pre_balance = None
    for stage in [1, 2, 3]:
        begintime = time.time()
        loop = always_get_an_event_loop()
        QA_list, reference_list = loop.run_until_complete(
            async_extract_stage(stage, max_cnt)
        )

        prefix = f"../reproduce/dataset_textbook/{data_name}_qa"
        os.makedirs(prefix, exist_ok=True)
        question_file_path = f"{prefix}/{stage}_stage.json"
        ref_file_path = f"{prefix}/{stage}_stage_ref.json"
        with open(question_file_path, "w", encoding="utf-8") as f:
            json.dump(QA_list, f, ensure_ascii=False, indent=4)
        with open(ref_file_path, "w", encoding="utf-8") as f:
            json.dump(reference_list, f, ensure_ascii=False, indent=4)

        print(f"The questions-answers of {data_name} have written to {question_file_path}")
        end_time = time.time()
        hours, minutes, seconds = get_time(begintime, end_time)
        print(f"Total time: {hours}h {minutes}m {seconds}s")