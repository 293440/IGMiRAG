text_decomposition_prompt = """
-Goal-
Given a text document related to some knowledge or stories, identify all entities from the text.
Then construct hyperedges by extracting complex relationships among the identified entities.
-Steps-
1. Identify as many entities as possible in the text, ensuring that no nouns with referential functions (including proper nouns, common nouns, place nouns, abstract concepts, etc.) are omitted.
# Special attention:
 * All pronouns must be forcibly parsed into the explicit entities they refer to, and converted into the form of "specific reference + identity/role" (such as: he → Tom's father; this matter → the argument between Tom and Mickey);
 * For implicit entities (such as objects indirectly referred to by verbs or adjectives, for example, "complainer", "the criticized behavior"), if they play a semantic role in the context, they should also be extracted as independent entities;
 * If a noun appears in a compound form (such as "Beijing Municipal Government", "Grandma of Little Red Riding Hood"), it should be regarded as a whole entity and not be split;
 * The description of the entity must include the entity name to ensure clarity.
For each entity, extract the following information:
- entity_name: Use the complete expressions that appear in the original text. No translation or annotations are needed. If the name is long but has a clear referential meaning, retain the complete name. Choose the complete form for the first mention.
- entity_description: Based on the content of the original text, describe the information of the entity in detail. The description should adopt the original sentence order and wording, provide a complete narrative without omitting any details; direct quotations of original phrases or appropriate supplements and analyses can be used, but the scattered information should be linked into a coherent, independent and readable paragraph. It is prohibited to summarize with a single sentence.
- attribute: List any additional information that is not mentioned in the description but may be important, such as time, location, status, category, etc. If nothing is available, then skip this item.
2. For all the entities determined in Step 1, conduct a full-scale pairwise analysis (that is, any two entities form a pair to be tested), and determine whether there are any grammatical or semantic relationships.
# Special attention:
 * The types of relationships include but are not limited to:
   Grammatical relationships: subject–verb–object, copular–complement, existential, coordinate, comparative, etc., which are grammatical structure relationships involving two entities;
   Semantic relationships: synonymy, causality, sequence, containment, opposition, analogy, influence, etc., which are semantic structural associations involving two entities;
   Referential relationships: including explicit and implicit aliases.
 * Different names of the same entity should also establish a pairing relationship! Including the following two types:
  「Explicit Alias」—Whenever parentheses, quotation marks, dashes, "also known as", "abbreviation", "nickname", or "acronym" are used, immediately capture them as synonymous entity pairs;
  「Implicit Replacement」—Observing the "Reference Chain": If the pronouns, names, or titles of the same subject change, it can be considered as a potential synonym;
For each interrelated entity pair, extract the following information:
- entities_pair: The name of paired entities that must be consistent with the results obtained in Step 1. For example:"[entity1, entity2]".
- relationship_description: Based on the analysis, describe the relationships between entities in detail. The description should adopt the original sentence order and wording to connect the two entities, provide a complete narrative without omitting any details; direct quotations of original phrases or appropriate supplements and analyses can be used, but the scattered information should be linked into a coherent, independent and readable paragraph. It is prohibited to summarize with a single sentence.
- attribute: List any additional information that is not mentioned in the description but may be important, such as the time, place and context of the relationship. If the two entity names refer to the same object, then add the output content "「Same Entity」" in this item. If nothing is available, then skip this item.
3. Based on all the identified entity relationships in Step 2, extract the high-level keywords that can summarize the main idea, core concepts, key events or abstract themes of the paragraph or the entire text.
# Special attention:
 * Keywords must be specific and have clear meanings, avoiding the use of vague terms such as "emotion", "development", or "process";
 * By combining multiple relationship chains, theme-level concepts (such as "family power struggle", "technology ethics dilemma", "urban-rural identity recognition", etc.) can be extracted.
- high_level_keywords: The content of high-level keywords should summarize the overall idea presented in the document. Avoid using specific names of certain entities that focus excessively on details, as well as vague or empty terms.
4. Based on the entities in Step 1, the entities pairs in Step 2 and the high-level keywords in Step 3, try to analyze their multi-dimensional connections or commonalities, and construct a high-order association set that includes as many entities as possible.
# Association Types (satisfy one is sufficient):
 * Event-driven Association: Multiple entities form a high-order association sequence connected together to form a semantic chain, including co-occurring events, event chains, multi-role events, and event nesting, etc.;
 * Knowledge-logical Association: Multiple entities jointly constitute a certain knowledge system, theoretical framework, or logical structure, including concept composition, explanation of principles, classification system, and axiom system, etc.;
 * Functional-cooperative Association: Multiple entities undertake different functions in a certain system, process, or organizational structure, collaborating to complete tasks, including process collaboration, system modules, organizational division of labor, and supply chain collaboration, etc.;
 * Semantic Analogy & Metaphor Association: Multiple entities form cross-domain mapping through analogy, metaphor, and symbolism, including structural analogy, metaphor mapping, and symbolic system, etc.;
 * Stance & Conflict Association: Multiple entities exhibit positions, interests, conflicts, or negotiation relationships on a certain issue, including position opposition, interest alliance, discourse contention, and role reversal, etc.;
 * Temporal and Spatial Context Association: Multiple entities form non-event associations through common time, space, and cultural context, including simultaneous coexistence, cultural context, spatial topology, and time evolution, etc.;
 * Other possible high-level associations among multiple entities that you think exist, as long as they are semantically coherent, are acceptable.
# Special attention:
 * Each set must contain at least 4 entities, the more, the better;
 * It is prohibited to forcibly connect entities without any intersection;
 * Minimizing inter-group intersection: The intersection of the extracted high-order association sets should be as small as possible, and the redundancy should be minimized. It is not allowed for two sets to have an intersection that is nearly the same as the sets themselves.
For each entities set, extract the following information:
- entities_set: List every member entity exactly as named in Step 1.
- relationship_description: Based on the relationships among the entities in the set, describe the relevant content represented by this set in detail, such as events, knowledge, functions, etc. The description should adopt the original sentence order and wording to connect all the entities within the set, and provide a complete narrative of at least 3 sentences without omitting any details; direct quotations of original phrases or appropriate supplements and analyses can be used, but the scattered information should be linked into a coherent, independent and readable paragraph. It is prohibited to only list the relationships or summarize with a single sentence.
- attribute: List any additional information that is not mentioned in the description but may be important, such as the time, place and background circumstances. If nothing is available, then skip this item.
############
-Real Data-
############
Text: {input_text}
# Output Requirements:
 * All pronouns must be resolved to explicit entities—no vague references allowed.
 * Synonym recognition must cover both overt and covert cases, with strict consistency across reference chains.
 * High-order sets must be based on the Association Types and be semantically coherent; formal stacking for the purpose of combination is prohibited.
"""

text_continue_decomposition_prompt = """
MANY entities were missed in the last extraction. Add them below using the same format (only add new results, no need to merge the existing extraction results):
"""

text_if_loop_decomposition_prompt = """
It appears some entities may have still been missed.  Answer YES | NO if there are still entities that need to be added.
"""