import json
import re
from typing import List

from IGMiRAG.build.component import Entity, Attribute
from IGMiRAG.build.component.entity_description import Entity_Description
from IGMiRAG.build.component.high_relationship import High_Relationship
from IGMiRAG.build.component.low_relationship import Low_Relationship
from IGMiRAG.build.component.relationship_description import Relationship_Description
from IGMiRAG.storage import Mapper

from IGMiRAG.storage.HGDB_storage import HypergraphStorage

# Used for directly adding vertices
async def add_vertex(HG: HypergraphStorage, vertex: any, fusion_weight:int = 0):
    if await HG.async_has_vertex(vertex.hash_id):
        data = await HG.async_get_vertex(vertex.hash_id)
        data['weight'] += 1 + fusion_weight
    else:
        if isinstance(vertex, Entity):
            type = 'entity'
        elif isinstance(vertex, Entity_Description):
            type = 'entity_description'
        elif isinstance(vertex, Attribute):
            type = 'attribute'
        elif isinstance(vertex, Low_Relationship):
            type = 'low_relationship'
        elif isinstance(vertex, High_Relationship):
            type = 'high_relationship'
        elif isinstance(vertex, Relationship_Description):
            type = 'relationship_description'
        else:
            raise ValueError("Unknown vertex type in add_vertex pipeline")

        data = dict(
            type=type,
            weight=fusion_weight + 1
        )
    await HG.async_upsert_vertex(vertex.hash_id, data)


# When adding hyperedges, they are used to complete the vertices.
async def check_vertices(vertices_look_up: list, vertices_list: List):
    new_vertices = []
    for vertex in vertices_list:
        if vertex.hash_id not in vertices_look_up:
            new_vertices.append(vertex)
    return new_vertices


# Used for directly adding hyperedges
async def add_hyperedge(HG: HypergraphStorage, vertex_set: (set, list, tuple)):
    if await HG.async_has_hyperedge(vertex_set):
        data = await HG.async_get_hyperedge(vertex_set)
        data['weight'] += 1
    else:
        data = dict(
            weight=1,
        )
    await HG.async_upsert_hyperedge(vertex_set, data)

# Used to convert vertices into stored content
async def transform_vertices(vertices_list: any, type: str):
    transform_vertices_list = []
    match type:
        case 'entity':
            for vertex in vertices_list:
                transform_vertices_list.append({'hash_id': vertex.hash_id,
                                                'human_readable_id': vertex.human_readable_id,
                                                'type': type,
                                                'context': vertex.raw_context,
                                                'description': vertex.description,
                                                'attribute': vertex.attribute,
                                                'text_hash_id': json.dumps(vertex.text_hash_id)})
        case 'entity_description':
            for vertex in vertices_list:
                transform_vertices_list.append({'hash_id': vertex.hash_id,
                                                'human_readable_id': vertex.human_readable_id,
                                                'type': type,
                                                'context': vertex.raw_context,
                                                'embedding': None})
        case 'attribute':
            for vertex in vertices_list:
                transform_vertices_list.append({'hash_id': vertex.hash_id,
                                                'human_readable_id': vertex.human_readable_id,
                                                'type': type,
                                                'context': vertex.raw_context})
        case 'low_relationship':
            for vertex in vertices_list:
                transform_vertices_list.append({'hash_id': vertex.hash_id,
                                                'human_readable_id': vertex.human_readable_id,
                                                'type': type,
                                                'context': vertex.raw_context,
                                                'description': vertex.description,
                                                'attribute': vertex.attribute,
                                                'unique_relationship': json.dumps(list(vertex.unique_relationship)),
                                                'text_hash_id': json.dumps(vertex.text_hash_id)})
        case 'low_relationship_description':
            for vertex in vertices_list:
                transform_vertices_list.append({'hash_id': vertex.hash_id,
                                                'human_readable_id': vertex.human_readable_id,
                                                'type': type,
                                                'context': vertex.raw_context,
                                                'embedding': None})
        case 'high_relationship':
            for vertex in vertices_list:
                transform_vertices_list.append({'hash_id': vertex.hash_id,
                                                'human_readable_id': vertex.human_readable_id,
                                                'type': type,
                                                'context': vertex.raw_context,
                                                'description': vertex.description,
                                                'attribute': vertex.attribute,
                                                'unique_relationship': json.dumps(list(vertex.unique_relationship)),
                                                'text_hash_id': json.dumps(vertex.text_hash_id)})
        case 'high_relationship_description':
            for vertex in vertices_list:
                transform_vertices_list.append({'hash_id': vertex.hash_id,
                                                'human_readable_id': vertex.human_readable_id,
                                                'type': type,
                                                'context': vertex.raw_context,
                                                'embedding': None})
    return transform_vertices_list


def split_string_by_multi_markers(content: str, markers: list[str]) -> list[str]:
    """Split a string by multiple markers"""
    if not markers:
        return [content]
    results = re.split("|".join(re.escape(marker) for marker in markers), content)
    return [r.strip() for r in results if r.strip()]