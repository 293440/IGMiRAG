import json
import re

# Used to convert vertices into stored content
def transform_vertices(vertices_list: any, type: str):
    transform_vertices_list = []
    match type:
        case 'query':
            for vertex in vertices_list:
                transform_vertices_list.append({'hash_id': vertex.hash_id,
                    'human_readable_id': vertex.human_readable_id,
                    'question': vertex.question,
                    'rewrite_question': vertex.rewrite_question,
                    'key_entities': json.dumps(vertex.key_entities),
                    'keywords': json.dumps(vertex.keywords),
                    'layer': vertex.layer,
                    'matching_score': vertex.matching_score,
                    'depth': vertex.depth,
                    'retrieval_list': json.dumps(vertex.retrieval_list),
                    'answer': vertex.answer,
                    })

    return transform_vertices_list

def split_string_by_multi_markers(content: str, markers: list[str]) -> list[str]:
    """Split a string by multiple markers"""
    if not markers:
        return [content]
    results = re.split("|".join(re.escape(marker) for marker in markers), content)
    return [r.strip() for r in results if r.strip()]
