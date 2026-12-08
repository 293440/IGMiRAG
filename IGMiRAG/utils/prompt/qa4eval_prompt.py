answer4qa_prompt = """
---Goal---
You are a helpful assistant responding to questions about data in the tables provided, your task is to analyze the data tables provided and corresponding questions meticulously.

---Data tables---
{info}

---Example---
 -input-
 Question: When was Neville A. Stanton's employer founded?
 -output-
 Thought: The employer of Neville A. Stanton is University of Southampton. The University of Southampton was founded in 1862.
 Answer: 1862.

---Query---
 -input-
 Question: {query}
 Your response start after "Thought: ", where you will methodically break down the reasoning process, illustrating how you arrive at conclusions.
 Conclude with "Answer: " to present a concise, definitive response, devoid of additional elaborations.
 -output-
"""

answer4AIGC_prompt = """
---Goal---
You are a helpful assistant responding to questions about data in the tables provided, your task is to analyze the data tables provided and corresponding questions meticulously.

---Data tables---
{info}

---Example---
 -input-
 Question: What were the key design features and operational capabilities of the Polar Satellite Launch Vehicle (PSLV) in relation to its development history, and how did these features contribute to its success in launching satellites, particularly in the context of India's evolving space ambitions?
 -output-
 The Polar Satellite Launch Vehicle (PSLV) was designed and operated by the Indian Space Research Organisation (ISRO) as a medium-lift launch vehicle specifically developed to place satellites into sun-synchronous orbits, facilitating India's autonomy in satellite launches that were previously reliant on foreign providers, especially during the 1990s. The PSLV's development began with comprehensive studies in 1978, culminating in a configuration that utilized solid and liquid propulsion systems alternately. Notably, it features a first stage solid rocket booster with hydroxyl-terminated polybutadiene-bound propellant, which provides significant thrust, while the introduction of strap-on boosters allowed for increased payload capacities. A crucial aspect of PSLV's design is its reliability, having undergone several iterative improvements which enhanced its precision in payload delivery. Its operational capabilities are particularly highlighted by its ability to deploy multiple satellites in a single flight, exemplified by the record-setting PSLV-C37 mission, where 104 satellites were successfully launched simultaneously. Overall, the combination of a robust design, high adaptability for multiple missions, and continuous technological advancements have established the PSLV as a key asset in India's space exploration efforts, supporting both domestic requirements and international satellite deployments.

---Query---
 -input-
 Question: {query}
 The information you are responding with can only be obtained from the provided table.
 If possible, please provide an accurate and comprehensive answer directly in one or two paragraphs, with a word count of approximately 450 to 600 words.
 -output-
"""