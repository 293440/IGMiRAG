import os
import json

from ...config import IGMiConfig
from ...storage.storage import storage
from ..component.document import document
from ...logging import info_timer


class Document_pipline():

    def __init__(self, config:IGMiConfig):
        

        self.config = config
        self.documents_path = self.load_document_path() # Document path
        self.indices = self.config.indices # Indices of each component
        self._documents = None
        self._hash_ids = None
        self._human_readable_id = None
        
        
    def integrity_check(self):
        if not os.path.exists(self.config.cache):
            os.makedirs(self.config.cache)
        elif self.cache_completion_check():
            pass
        else:
            self.delete_cache()
        
    def load_document_path(self):
        with open(self.config.document_hash_path,'r') as f:
            return json.load(f)['document_path']
            
    @property
    def documents(self):
        # Return the list of document components
        if self._documents is None:
            self._documents = []
            for path in self.documents_path:
                if path.endswith('.json'):
                    with open(path, 'r', encoding='utf-8-sig') as f:
                        raw_context =json.load(f)
                        # Concatenate into a single string
                        if 'unique_contexts' in path:
                            raw_context = '\n'.join(raw_context)
                        else:
                            result = []
                            for item in raw_context:
                                result.append(f"title: {item['title']}, text: {item['text']}")
                            raw_context = '\n'.join(result)
                elif path.endswith('.txt'):
                    with open(path, 'r', encoding='utf-8') as f:
                        raw_context = f.read()
                self._documents.append(document(raw_context,path,self.config.semantic_text_splitter)) # Call the document component
        return self._documents
    
    @property
    def hash_ids(self):
        # Return a list of hash values of the original text in all document components
        if not self._hash_ids:
            self._hash_ids = [doc.hash_id for doc in self.documents]
        return self._hash_ids
    
    @property
    def human_readable_ids(self):
        if not self._human_readable_id:
            self._human_readable_id = [doc.human_readable_id for doc in self.documents]
        return self._human_readable_id
    
    
    def store_documents_data(self):
        doc_list = []
        for doc in self.documents:
            doc_list.append({'doc_id':doc.human_readable_id,
                             'doc_hash_id':doc.hash_id,
                             'text_id':doc.text_human_readable_id,
                             'text_hash_id':doc.text_hash_id,
                             'path':doc.path})
        storage(doc_list).save_parquet(self.config.documents_path,append= os.path.exists(self.config.documents_path)) # Store as '/documents.parquet'
        self.config.console.print('[green]Documents stored[/green]')
        
    def store_text_data(self):
        text_list = []
        
        self.config.tracker.set(len(self.documents),desc="Processing text")
        for doc in self.documents:
            doc.split() # split to chunk
            for text in doc.text_units:
                text_list.append({'text_id':text.human_readable_id,
                                'hash_id':text.hash_id,
                                'type':'text',
                                'context':text.raw_context,
                                'doc_id':doc.human_readable_id,
                                'doc_hash_id':doc.hash_id,
                                'embedding':None,})
            self.config.tracker.update()
        self.config.tracker.close()
        storage(text_list).save_parquet(self.config.text_path,append= os.path.exists(self.config.text_path)) # Store as '/text.parquet'
        self.config.console.print('[green]Texts stored[/green]')
        
    def store_readable_index(self) -> None:
        
        self.indices.store_all_indices(self.config.indices_path)
        
    def cache_completion_check(self) -> bool:
        # Check which files exist in the "files" directory.
        files_name = ['documents.parquet','text.parquet','indices.json']
        files = os.listdir(self.config.cache)
        return all([file in files for file in files_name]) # checks whether all elements are True, that is, whether all three files exist.
    
    def delete_cache(self) -> None:
        # Delete the existing files in the cache directory
        for file in os.listdir(self.config.cache):
            os.remove(os.path.join(self.config.cache,file))    
        self.config.console.print('[red]There exist incomplete cache,deleted[/red]')
        
    def increment_doc(self) -> None:
        if os.path.exists(self.config.documents_path):
            # If the path /cache/documents.parquet exists
            exist_doc_id = storage.load_parquet(self.config.documents_path)['doc_hash_id'].tolist()
            increment_doc_id = list(set(self.hash_ids) - set(exist_doc_id)) # Obtain a hash_id that is not already present in the existing hash.
            self._documents = [doc for doc in self.documents if doc.hash_id in increment_doc_id] # Switch to the newly added list of document components
        else:
            self._documents = self.documents # The document path does not exist. Obtain the list of document components.
        self.documents_path = [doc.path for doc in self.documents] # List of document paths
        self._hash_ids = None
        
    
    @info_timer(message='Document Pipeline')
    async def main(self):
        self.integrity_check() # Cache check for storage
        self.increment_doc() # Obtain the newly added doc
        self.store_text_data() # Process the obtained chunk and store it
        self.store_documents_data() # Store the doc file as '/documents.parquet'
        self.store_readable_index() # Store the indices of each component as '/indices.json'
            
        
        
        
        
        
        
        
