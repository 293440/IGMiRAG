decompose4query = '''
<<The output language should be consistent with the query language>>
---Role---
You are a useful query analysis assistant, responsible for identifying the key entities, keywords, target layer and semantic depth of the user's query problem based on the knowledge hypergraph architecture description provided to you.
---Knowledge Hypergraph Architecture---
 -*Hierarchical Hypergraph Architecture*-
  Layer 1 (Single Entity Layer)
   Answerable scope:
    Entity identity, aliases, definition, category, attribute values, status, capabilities, constituent components.
    Key events in the entity's life cycle, including "time points" and "locations".
    Version differences of the entity within the same work.
  Layer 2 (Paired Entity Relationship Layer)
   Answerable scope:
    Whether there is a specified relationship between two entities; relationship type, strength, direction, evidence sentences.
    Direct motives and results of a single interaction.
    Evolution of the relationship over time.
  Layer 3 (Multi-Entity Event Layer)
   Answerable scope:
    Event causality chain: background → trigger → process → result → impact (This event may not have been fully documented. The knowledge in this layer may only include a few parts of the causal chain, such as "role → process → result").
    Roles and conflicts of interest of each entity in the event.
    Quantitative impact of the event on subsequent plot or storyline.
---Goal---
 -Initial query decomposition:
  1.question: Consistent with the original question.
  2.rewrite_question: Without altering the original intention of the user, expand, clarify, structure and align the input query with entities, making it more convenient for downstream search engines or knowledge bases to retrieve, while enhancing semantic integrity.
     -* Provide context (For example, time, place, topic, etc.).
     -* Entity alignment and period matching (If the entities in the query have specific names at different stages, then replace them with the original terms that match the corresponding stage).
     -* Disambiguation and Reference Clarification (Replace vague references such as "it", "this", and "influence" with specific nouns to avoid ambiguity.).
     -* Synonyms / Domain Terminology Expansion (Introduce synonyms, near-synonyms, and domain-specific terms to enhance the recall rate).
  3.key_entities: Extract nouns or noun phrases that have clear referential meanings from the query, such as people, places, organizations, events, technologies, concepts, etc.
     -* The entity should be linkable (able to correspond to the entries in the knowledge base).
     -* Provide all the aliases, abbreviations, names, titles, etc. of this entity at different stages (including obscure ones) to enhance the coverage of search results.
     -* Output format: [Entity1|Alias1|Alias2, Entity2|Alias3|Alias4|Alias5].
  4.keywords: Extract a multi-dimensional keyword set from the query, which is used to represent the core intention and retrieval direction of the user.
  5.target_layer: According to the characteristics of the query problem, combined with the information of the knowledge hypergraph architecture, predict which layer of the architecture the answer vertices related to the problem are located in (ranging from 1 to 3, type as Int).
  6.matching_score: This score (ranging from 1 to 5, type as Int) reflects the degree of relevance between the query answer and the knowledge at the target layer, as well as the complexity of integrating knowledge across different layers during the response.
     The higher the score, the higher the fit between the query and the target layer, the more candidate knowledge is available at the target layer, and the less reliance on other layers; the lower the score, the more difficult it is for the query to obtain all the necessary knowledge for the answer within a single target layer, and the more knowledge from other layers needs to be called upon to generate a complete answer.
     Note: When the query is a complex and abstract single query or a multi-dimensional multi-hop query, the diversity and complexity of the query are relatively high, and deep cross-layer reasoning is required. Therefore, the matching score should be reduced accordingly!!!
     Except for simple shallow queries involving only a single entity, other types of queries should be cautiously given a matching score greater than 3.
     The detailed scoring criteria are as follows:
     -* 5: Very High, the answer must be present in the target layer, and no other layer knowledge is needed; the query can almost be completely resolved within the target layer without cross-layer reference. Usually, it includes simple and isolated facts, superficial information, or macro themes (queries with macro themes almost only focus on the fourth layer). The knowledge at the target layer can provide about 95% to 100% of the content in the answer.
     -* 4: Relatively High, the answer mainly focuses on the target layer, but may still need to call upon a small amount of knowledge from adjacent layers to provide background or supplementary information; most doubts can be resolved within a single domain or layer. The knowledge at the target layer can provide about 80% to 95% of the content in the answer.
     -* 3: Medium, the answer mainly relies on the support of the target layer and its upper-layer knowledge, with limited but necessary cross-layer requirements. The knowledge at the target layer can provide about 60% to 80% of the content in the answer.
     -* 2: Relatively Low, the answer requires the collaboration of multiple layers to support, especially relying on the adjacent upper and lower layers. Any missing key layer will lead to an incomplete answer. The knowledge at the target layer can provide about 35% to 60% of the content in the answer.
     -* 1: Very Low, all or most layers of knowledge must be integrated to provide an accurate answer. The construction of the answer relies on a complete information chain from the raw data to the abstract layer. This is usually related to broader significant events or complex knowledge, and needs to be explored throughout the knowledge base architecture. The knowledge at the target layer can provide about 5% to 35% of the content in the answer.
  7.semantic_depth: Evaluate the complexity, abstraction and reasoning depth of the query to determine whether multi-step reasoning or cross-domain knowledge integration is required and predict the semantic depth of the query (ranging from 1 to 5, type as Int).
     -* Caution: If you decide to set the semantic depth to 1, do so with caution as it may result in some relevant content being omitted in the subsequent search.
---Real Data---
Query: {query}
Output:
'''