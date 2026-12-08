from typing import List, Dict, Any
import json
import os
import asyncio

from ..component import (
    Entity,
    Entity_Description,
    Attribute,
    Low_Relationship,
    High_Relationship,
    Relationship_Description,
)

from ...storage import storage
from ...config import IGMiConfig
from ...logging import info_timer
from ...storage.HGDB_storage import HypergraphStorage
from ...utils.hypergraph_operator import add_vertex, add_hyperedge, check_vertices, transform_vertices, split_string_by_multi_markers

type_components = {
    'entity': Entity,
    'entity_description': Entity_Description,
    'entity_attribute': Attribute,
    'low_relationship': Low_Relationship,
    'low_relationship_description': Relationship_Description,
    'low_relationship_attribute': Attribute,
    'high_relationship': High_Relationship,
    'high_relationship_description': Relationship_Description,
    'high_relationship_attribute': Attribute,
}

class Hypergraph_pipeline:
    

    def __init__(self, config:IGMiConfig):
        # --------------------------------------------------------------------------------------------------------------
        self.config = config
        self.indices = self.config.indices # Download the existing component index
        self.prompt_manager = self.config.prompt_manager
        self.console = self.config.console
        # --------------------------------------------------------------------------------------------------------------
        self.data, self.processed_data = self.load_data()  # The data is unprocessed
        # --------------------------------------------------------------------------------------------------------------
        # Hierarchical Heterogeneous Hypergraph
        self.HHHG = HypergraphStorage(config=config)
        # --------------------------------------------------------------------------------------------------------------
        # Key cache library. Keys that have already been in the cache library are not allowed
        self.key_cache = set()
        # --------------------------------------------------------------------------------------------------------------
        # Entity group
        self.entities, self.entities_lookup \
            = self.load_components('entity')
        self.N_descriptions, self.N_descriptions_lookup \
            = self.load_components('entity_description')
        self.N_attributes, self.N_attributes_lookup \
            = self.load_components('entity_attribute')
        # --------------------------------------------------------------------------------------------------------------
        # Binary relation group
        self.low_relationships, self.low_relationships_lookup \
            = self.load_components('low_relationship')
        self.LR_descriptions, self.LR_descriptions_lookup \
            = self.load_components('low_relationship_description')
        self.LR_attributes, self.LR_attributes_lookup \
            = self.load_components('low_relationship_attribute')
        # --------------------------------------------------------------------------------------------------------------
        # Multivariate relationship group
        self.high_relationships, self.high_relationships_lookup \
            = self.load_components('high_relationship')
        self.HR_descriptions, self.HR_descriptions_lookup \
            = self.load_components('high_relationship_description')
        self.HR_attributes, self.HR_attributes_lookup \
            = self.load_components('high_relationship_attribute')
        # --------------------------------------------------------------------------------------------------------------
        # Create dedicated locks for each type of component
        self.cache_lock = asyncio.Lock()
        self.entity_lock = asyncio.Lock()
        self.low_relationship_lock = asyncio.Lock()
        self.high_relationship_lock = asyncio.Lock()
        self.HHHG_lock = asyncio.Lock()

    # ------------------------------------------------------------------------------------------------------------------
    def check_processed(self,data:Dict)->bool:
        if data.get('processed'):
            return False
        return True
    # ------------------------------------------------------------------------------------------------------------------
    def load_data(self)-> tuple[list[Any], list[Any]]:
        data_list = []
        processed_data = []
        with open(self.config.text_decomposition_path, 'r', encoding='utf-8') as f:
            for line in f:
                data = json.loads(line)
                if self.check_processed(data): # Unprocess
                    data_list.append(data)
                else:
                    processed_data.append(data)
        return data_list,processed_data # Return the list of unprocessed chunks and the list of processed chunks

    def load_components(self, type):
        match type:
            case 'entity':
                load_path = self.config.entities_path
            case 'entity_description':
                load_path = self.config.E_descriptions_path
            case 'entity_attribute':
                load_path = self.config.E_attributes_path
            # -----------------------------------------------------------------------
            case 'low_relationship':
                load_path = self.config.low_relationships_path
            case 'low_relationship_description':
                load_path = self.config.LR_descriptions_path
            case 'low_relationship_attribute':
                load_path = self.config.LR_attributes_path
            # -----------------------------------------------------------------------
            case 'high_relationship':
                load_path = self.config.high_relationships_path
            case 'high_relationship_description':
                load_path = self.config.HR_descriptions_path
            case 'high_relationship_attribute':
                load_path = self.config.HR_attributes_path
            # -----------------------------------------------------------------------
            case _:
                print("Unknown type to load, please make sure the type is right!")
                return [],{}

        if os.path.exists(load_path):
            df = storage.load(load_path)
            components = [type_components[type].from_df_row(row) for _, row in df.iterrows()]
            components_lookup = {comp.hash_id: comp for comp in components}
            self.key_cache.update(components_lookup.keys())
            return components, components_lookup  # List of related objects | Hash: Tuple of related objects
        return [], {}

    # ------------------------------------------------------------------------------------------------------------------
    async def build_hypergraph(self):
        """
        Process the response data of the LLM after chunk decomposition, and generate the hypergraph structures of the 1st, 2nd and 3rd layers.
        """
        self.config.tracker.set(len(self.data), desc="Building hypergraph")
        tasks = []

        for data in self.data:
            tasks.append(self.hypergraph_tasks(data))
        await asyncio.gather(*tasks)
        self.config.tracker.close()

    async def hypergraph_tasks(self, data: Dict):
        text_hash_id = data.get('text_hash_id')

        response = data.get('response')
        if isinstance(response, dict):
            Output = response.get('Output')
            assert Output is not None, \
                f"Failed to extract Output from the response"

            entities = Output.get('entities') # List of entities
            low_relationships = Output.get('low_relationships') # List of low-order relationships
            high_level_keywords = Output.get('high_level_keywords')  # High-level keyword list, not involved in the construction of the hypergraph
            high_relationships = Output.get('high_relationships')  # List of high-order relationships

            if entities is not None:
                await self.entities_pipeline(entities, text_hash_id)
            if low_relationships is not None:
                await self.low_relationships_pipeline(low_relationships, text_hash_id)
            if high_relationships is not None:
                await self.high_relationships_pipeline(high_relationships, text_hash_id)

            data['processed'] = True
            self.config.tracker.update()
        else:
            print('text decomposition result is not a dict', response)
            self.config.tracker.update()

    # ------------------------------------------------------------------------------------------------------------------
    async def entities_pipeline(self, entities: List[Dict], text_hash_id: str):
        """
        Extract entity group
        """
        for entity_group in entities:
            try:
                entity = (entity_group.get('entity_name') or '').strip()
                entity_description = (entity_group.get('entity_description') or '').strip() # Entity Description
                if entity_description == '':
                    continue
                attribute = (entity_group.get('attribute') or '').strip() # Entity Attribute
            except Exception as e:
                continue

            entity = Entity(entity, text_hash_id=[text_hash_id])
            if entity.hash_id not in self.entities_lookup and entity.hash_id in self.key_cache:
                entity = Entity(f'{entity.raw_context} ', text_hash_id=[text_hash_id])

            # Determine whether the entity already exists
            async with self.entity_lock:
                if entity.hash_id in self.entities_lookup:
                    if self.entities_lookup[entity.hash_id].description is not None:
                        await self.entity_fusion(entity,entity_description,attribute,text_hash_id)
                        continue
                    entity = self.entities_lookup[entity.hash_id]
                    entity.add_text_hash_id(text_hash_id)

            entity_description = Entity_Description(entity_description)
            if entity_description.hash_id == entity.hash_id or entity_description.hash_id in self.key_cache:
                entity_description = Entity_Description(f"「{entity.raw_context}」" + entity_description.raw_context)
            attribute = Attribute(f"<{entity.raw_context}>" + attribute)

            # Set the ancillary information of the entity
            entity.set_Info(entity_description.hash_id, attribute.hash_id)

            async with self.entity_lock:
                if entity.hash_id not in self.entities_lookup:
                    self.entities.append(entity)
                    self.entities_lookup[entity.hash_id] = entity

                self.N_descriptions.append(entity_description)
                self.N_descriptions_lookup[entity_description.hash_id] = entity_description

                self.N_attributes.append(attribute)
                self.N_attributes_lookup[attribute.hash_id] = attribute
            async with self.cache_lock:
                self.key_cache.add(entity.hash_id)
                self.key_cache.add(entity_description.hash_id)
                self.key_cache.add(attribute.hash_id)

    async def entity_fusion(self, entity: Entity, entity_description: str, attribute: str, text_hash_id: str):
        """
        Entity Fusion Function
        """
        N = self.entities_lookup[entity.hash_id]

        N.add_text_hash_id(text_hash_id) # Add source chunk

        # Record the relevant information of the previous entity nodes
        old_ND_id = N.description  # ND_id
        old_A_id = N.attribute  # NA_id

        if old_ND_id is not None and old_A_id is not None:
            # Search for the corresponding existing object
            old_ND = self.N_descriptions_lookup[old_ND_id] # ND
            old_A = self.N_attributes_lookup[old_A_id] # NA

            # Search for the corresponding existing object and update the old object. At this point, the id has changed.
            old_ND.add(entity_description) # new ND
            old_A.add(attribute)

            ND = old_ND
            A = old_A
        else:
            ND = Entity_Description(entity_description)
            if ND.hash_id == entity.hash_id or ND.hash_id in self.key_cache:
                ND = Entity_Description(f"「{entity.raw_context}」" + ND.raw_context)
            A = Attribute(f"<{entity.raw_context}>" + attribute)

        # Update the associated information id in the entity.
        N.set_Info(ND.hash_id, A.hash_id)

        # Delete the old objects in the key-value pair.
        self.N_descriptions_lookup.pop(old_ND_id)
        self.N_descriptions_lookup[ND.hash_id] = ND
        self.N_attributes_lookup.pop(old_A_id)
        self.N_attributes_lookup[A.hash_id] = A

        async with self.cache_lock:
            self.key_cache.remove(old_ND_id)
            self.key_cache.add(ND.hash_id)
            self.key_cache.remove(old_A_id)
            self.key_cache.add(A.hash_id)

    # ------------------------------------------------------------------------------------------------------------------
    async def low_relationships_pipeline(self, low_relationships: List[dict], text_hash_id: str):
        """
        Extract low-order relationship groups
        """
        entities = []
        high_relationships = []
        for low_relationship_group in low_relationships:
            try:
                entities_pair_str = (low_relationship_group.get('entities_pair') or '').strip()
                entities_pair = split_string_by_multi_markers(entities_pair_str,[',','，','、','[',']','(',')'])
                entities_pair = list(dict.fromkeys(entities_pair))
                # Only those with a value of 2 can be regarded as low-order associations.
                if len(entities_pair) > 2:
                    low_relationship_group['entities_set'] = ','.join(entities_pair)
                    high_relationships.append(low_relationship_group)
                    continue
                elif len(entities_pair) == 1:
                    low_relationship_group['entity_name'] = entities_pair[0]
                    low_relationship_group['entity_description'] = low_relationship_group.get(
                        'relationship_description', '') or ''
                    entities.append(low_relationship_group)
                    continue
                relationship_description = (low_relationship_group.get('relationship_description') or '').strip()
                if relationship_description == '':
                    continue
                attribute = (low_relationship_group.get('attribute') or '').strip()
            except Exception as e:
                continue
            # Constructing low-level association objects
            low_relationship = Low_Relationship(','.join(entities_pair), entities=entities_pair, text_hash_id=[text_hash_id])
            if not hasattr(low_relationship, 'unique_relationship'):
                print(low_relationship_group)
                continue

            # Create low-level association objects and insert the connection relationships into HHHG.
            async with self.HHHG_lock:
                await add_vertex(self.HHHG, low_relationship)
                for entity in low_relationship.entities_set:
                    await add_vertex(self.HHHG, entity)
                await add_hyperedge(self.HHHG, set(low_relationship.unique_relationship) | {low_relationship.hash_id})

            # Check if it already exists
            async with self.low_relationship_lock:
                if low_relationship.hash_id in self.low_relationships_lookup:
                    await self.low_relation_fusion(low_relationship, relationship_description, attribute, text_hash_id)
                    continue

            relationship_description = Relationship_Description(relationship_description)
            if relationship_description.hash_id == low_relationship.hash_id or relationship_description.hash_id in self.key_cache:
                relationship_description = Relationship_Description(f"「{entities_pair}」" + relationship_description.raw_context)
            attribute = Attribute(f"<{entities_pair}>" + attribute)

            low_relationship.set_Info(relationship_description.hash_id, attribute.hash_id)

            new_vertices = await check_vertices(self.entities_lookup, low_relationship.entities_set)  # Hyperedge check, returning the newly created and newly inserted node objects

            # Save various attributes to the list
            async with self.entity_lock:
                # The newly added entity node
                for vertex in new_vertices:
                    self.entities.append(vertex)
                    self.entities_lookup[vertex.hash_id] = vertex
            async with self.low_relationship_lock:
                self.low_relationships.append(low_relationship)
                self.low_relationships_lookup[low_relationship.hash_id] = low_relationship
                self.LR_descriptions.append(relationship_description)
                self.LR_descriptions_lookup[relationship_description.hash_id] = relationship_description
                self.LR_attributes.append(attribute)
                self.LR_attributes_lookup[attribute.hash_id] = attribute
            async with self.cache_lock:
                for vertex in new_vertices:
                    self.key_cache.add(vertex.hash_id)
                self.key_cache.add(low_relationship.hash_id)
                self.key_cache.add(relationship_description.hash_id)
                self.key_cache.add(attribute.hash_id)

        # There are cases where entities are wrongly extracted as lower-order associations.
        if entities:
            await self.entities_pipeline(entities, text_hash_id)
        # There are cases where high-order correlations are wrongly extracted as low-order correlations.
        if high_relationships:
            await self.high_relationships_pipeline(high_relationships, text_hash_id)

    async def low_relation_fusion(self, low_relationship:Low_Relationship, relationship_description:str, attribute:str, text_hash_id: str):
        """
        Low-order relationships fusion function
        """
        LR = self.low_relationships_lookup[low_relationship.hash_id]

        LR.add_text_hash_id(text_hash_id)  # Add source chunk

        # Add the relevant information of the previous relationship node before adding the source chunk record.
        old_LRD_id = LR.description
        old_A_id = LR.attribute

        # Search for the corresponding existing object
        old_LRD = self.LR_descriptions_lookup[old_LRD_id]
        old_A = self.LR_attributes_lookup[old_A_id]

        # Update the old object. At this point, the id has changed.
        old_LRD.add(relationship_description)
        old_A.add(attribute)

        LRD = old_LRD
        A = old_A

        # Update the associated information id in the relationship.
        LR.set_Info(LRD.hash_id, A.hash_id)

        # Delete the old objects in the key-value pair.
        self.LR_descriptions_lookup.pop(old_LRD_id)
        self.LR_descriptions_lookup[LRD.hash_id] = LRD
        self.LR_attributes_lookup.pop(old_A_id)
        self.LR_attributes_lookup[A.hash_id] = A

        async with self.cache_lock:
            self.key_cache.remove(old_LRD_id)
            self.key_cache.add(LRD.hash_id)
            self.key_cache.remove(old_A_id)
            self.key_cache.add(A.hash_id)

    # ------------------------------------------------------------------------------------------------------------------
    async def high_relationships_pipeline(self, high_relationships: List[dict], text_hash_id: str):
        """
        Extract high-order relationship groups
        """
        entities = []
        low_relationships = []
        for high_relationship_group in high_relationships:

            try:
                entities_set_str = (high_relationship_group.get('entities_set') or '').strip() # 获得多元实体列表
                entities_set = split_string_by_multi_markers(entities_set_str,[',','，','、','[',']','(',')'])
                entities_set = list(dict.fromkeys(entities_set))
                # Only those higher-order relationship groups with a count greater than 2 can be regarded as high-order associations.
                if len(entities_set) == 2:
                    high_relationship_group['entities_pair'] = entities_set_str
                    low_relationships.append(high_relationship_group)
                    continue
                elif len(entities_set) == 1:
                    high_relationship_group['entity_name'] = entities_set[0]
                    high_relationship_group['entity_description'] = high_relationship_group.get(
                        'relationship_description', '') or ''
                    entities.append(high_relationship_group)
                    continue
                relationship_description = (high_relationship_group.get('relationship_description') or '').strip()
                if relationship_description == '':
                    continue
                attribute = (high_relationship_group.get('attribute') or '').strip()
            except Exception as e:
                continue

            # Build high-level association objects
            high_relationship = High_Relationship(','.join(entities_set), entities=entities_set, text_hash_id=[text_hash_id])
            if not hasattr(high_relationship, 'unique_relationship'):
                continue

            # Insert the connection relationship into HHHG
            async with self.HHHG_lock:
                await add_vertex(self.HHHG, high_relationship)
                for entity in high_relationship.entities_set:
                    await add_vertex(self.HHHG, entity)
                await add_hyperedge(self.HHHG, set(high_relationship.unique_relationship) | {high_relationship.hash_id})

            # Check if it already exists
            async with self.high_relationship_lock:
                if high_relationship.hash_id in self.high_relationships_lookup:
                    await self.high_relation_fusion(high_relationship, relationship_description, attribute, text_hash_id)
                    continue

            relationship_description = Relationship_Description(relationship_description)
            if relationship_description.hash_id == high_relationship.hash_id or relationship_description.hash_id in self.key_cache:
                relationship_description = Relationship_Description(f"「{entities_set}」" + relationship_description.raw_context)
            attribute = Attribute(f"<{entities_set}>" + attribute)

            high_relationship.set_Info(relationship_description.hash_id, attribute.hash_id)

            new_vertices = await check_vertices(self.entities_lookup, high_relationship.entities_set)  # Return the node object of the newly created and newly inserted hypergraph structure

            # Save various attributes to the list
            async with self.entity_lock:
                # The newly added entity node
                for vertex in new_vertices:
                    self.entities.append(vertex)
                    self.entities_lookup[vertex.hash_id] = vertex
            async with self.high_relationship_lock:
                self.high_relationships.append(high_relationship)
                self.high_relationships_lookup[high_relationship.hash_id] = high_relationship
                self.HR_descriptions.append(relationship_description)
                self.HR_descriptions_lookup[relationship_description.hash_id] = relationship_description
                self.HR_attributes.append(attribute)
                self.HR_attributes_lookup[attribute.hash_id] = attribute
            async with self.cache_lock:
                for vertex in new_vertices:
                    self.key_cache.add(vertex.hash_id)
                self.key_cache.add(high_relationship.hash_id)
                self.key_cache.add(relationship_description.hash_id)
                self.key_cache.add(attribute.hash_id)


        # There are cases where entities are wrongly extracted as lower-order associations.
        if entities:
            await self.entities_pipeline(entities, text_hash_id)
        # There are cases where low-order correlations are wrongly extracted as high-order correlations.
        if low_relationships:
            await self.low_relationships_pipeline(low_relationships, text_hash_id)


    async def high_relation_fusion(self, high_relationship:High_Relationship, relationship_description:str,
                                   attribute:str, text_hash_id: str):
        """
        High-order relationships fusion function
        """

        HR = self.high_relationships_lookup[high_relationship.hash_id]

        HR.add_text_hash_id(text_hash_id)  # Add source chunk

        # Record the relevant information of the previous relationship nodes
        old_HRD_id = HR.description
        old_A_id = HR.attribute

        # Search for the corresponding existing object
        old_HRD = self.HR_descriptions_lookup[old_HRD_id]
        old_A = self.HR_attributes_lookup[old_A_id]

        # Update the old object. At this point, the id has changed.
        old_HRD.add(relationship_description)
        old_A.add(attribute)

        HRD = old_HRD
        A = old_A

        # Update the associated information id in the relationship.
        HR.set_Info(HRD.hash_id, A.hash_id)

        # Delete the old objects in the key-value pair.
        self.HR_descriptions_lookup.pop(old_HRD_id)
        self.HR_descriptions_lookup[HRD.hash_id] = HRD
        self.HR_attributes_lookup.pop(old_A_id)
        self.HR_attributes_lookup[A.hash_id] = A

        async with self.cache_lock:
            self.key_cache.remove(old_HRD_id)
            self.key_cache.add(HRD.hash_id)
            self.key_cache.remove(old_A_id)
            self.key_cache.add(A.hash_id)

    # ------------------------------------------------------------------------------------------------------------------
    def save_data(self):
        with open(self.config.text_decomposition_path, 'w', encoding='utf-8') as f:
            self.processed_data.extend(self.data)
            for data in self.processed_data:
                f.write(json.dumps(data, ensure_ascii=False) + '\n')

    # ------------------------------------------------------------------------------------------------------------------
    async def save(self):
        # Summarize the list of elements to be stored
        entities = await transform_vertices(self.entities, "entity")
        N_descriptions = await transform_vertices(self.N_descriptions, "entity_description")
        N_attributes = await transform_vertices(self.N_attributes, "attribute")
        low_relationships = await transform_vertices(self.low_relationships, "low_relationship")
        high_relationships = await transform_vertices(self.high_relationships, "high_relationship")
        LR_descriptions = await transform_vertices(self.LR_descriptions, "low_relationship_description")
        HR_descriptions = await transform_vertices(self.HR_descriptions, "high_relationship_description")
        LR_attributes = await transform_vertices(self.LR_attributes, "attribute")
        HR_attributes = await transform_vertices( self.HR_attributes, "attribute")

        # Perform persistence operations
        storage(entities).save_parquet(self.config.entities_path)
        storage(N_descriptions).save_parquet(self.config.E_descriptions_path)
        storage(N_attributes).save_parquet(self.config.E_attributes_path)
        storage(low_relationships).save_parquet(self.config.low_relationships_path)
        storage(LR_descriptions).save_parquet(self.config.LR_descriptions_path)
        storage(LR_attributes).save_parquet(self.config.LR_attributes_path)
        storage(high_relationships).save_parquet(self.config.high_relationships_path)
        storage(HR_descriptions).save_parquet(self.config.HR_descriptions_path)
        storage(HR_attributes).save_parquet(self.config.HR_attributes_path)

        self.console.print(
            '[green]Entities group, low_relationships group and high_relationships group[/green]')

    async def save_hypergraph(self):
        if not self.data:
            return None
        await self.HHHG.async_save_hypergraph()
        self.console.print('[green]Hypergraph stored[/green]')
    
    @info_timer(message='Hypergraph Pipeline')
    async def main(self):
        await self.build_hypergraph() # Extract and construct a HHHG
        await self.save() # Save each semantic element
        await self.save_hypergraph()  # Save the picture
        self.indices.store_all_indices(self.config.indices_path) # Save index
        self.save_data() # Re-save the LLM decomposition response of the chunk
        
        
        
            
    
    
                
        