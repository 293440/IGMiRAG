from enum import Enum
import os
import json
from rich.tree import Tree
import asyncio
import sys
import io
from ..config.IGMi_config import IGMiConfig

from .pipeline import (
    INIT_pipeline,
    Document_pipline,
    Text_pipline,
    Hypergraph_pipeline,
    Embedding_pipeline,
    HNSW_for_descriptions_pipeline,
)


class State(Enum):
    INIT = "INIT"
    DOCUMENT_PIPELINE = "Document pipeline"
    TEXT_PIPELINE = "Text pipeline" 
    HYPERGRAPH_PIPELINE = "Hypergraph pipeline"
    EMBEDDING_PIPELINE = "Embedding pipeline"
    HNSW_DESCRIPTIONS_PIPELINE = "HNSW for descriptions_pipeline"
    FINISHED = "FINISHED"
    ERROR = "ERROR"
    ERROR_LOG = "ERROR_LOG"
    ERROR_CACHE = "ERROR_CACHE"
    NO_ERROR = "NO_ERROR"
    
class IGMiRAG_build():
    def __init__(self, config:IGMiConfig):
        self._Current_state=State.INIT
        self.Error_type=State.NO_ERROR
        self.Is_incremental=False
        self.config=config
        self.console = self.config.console
        self.config.config_integrity()
        self._documents = None
        self._hash_ids = None
        self.observers = []



        # define the state to pipeline mapping
        self.state_pipeline_map = {
            State.DOCUMENT_PIPELINE: Document_pipline,
            State.TEXT_PIPELINE: Text_pipline,
            State.HYPERGRAPH_PIPELINE: Hypergraph_pipeline,
            State.EMBEDDING_PIPELINE: Embedding_pipeline,
            State.HNSW_DESCRIPTIONS_PIPELINE: HNSW_for_descriptions_pipeline,
        }
        
        # define the state sequence
        self.state_sequence = [
            State.INIT,
            State.DOCUMENT_PIPELINE,
            State.TEXT_PIPELINE,
            State.HYPERGRAPH_PIPELINE,
            State.EMBEDDING_PIPELINE,
            State.HNSW_DESCRIPTIONS_PIPELINE,
            State.FINISHED
        ]
        
    @property
    def state_dict(self):
        return {'Current_state':self.Current_state.value,
                'Error_type':self.Error_type.value,
                'Is_incremental':self.Is_incremental}
        
    @property
    def Current_state(self):
        return self._Current_state
    
    @Current_state.setter
    def Current_state(self,state:State):
        self._Current_state = state
        self.notify_state_change()
        
    def notify_state_change(self):
        
        for observer in self.observers:
            observer.update(self.Current_state.value)
    
    def add_observer(self,observer):
        
        self.observers.append(observer)
        

    def set_state(self,state:State):
        
        self.Current_state = state
        
    def get_state(self):
        
        return self.Current_state
    
    async def state_transition(self):

        try:
            while True:
                self.update_state_tree()
                index = self.state_sequence.index(self.Current_state)
                if self.Current_state != State.FINISHED:
                    self.Current_state = self.state_sequence[index+1] # Update the pipeline status to the next one
                
                if self.Current_state == State.FINISHED:
                    if self.Is_incremental:
                        # import sys, io
                        # sys.stdin = io.StringIO('y\n')  # Pre-emptively insert "y\n" into stdin
                        user_input = self.console.input("[bold green]Detected incremental file, Please enter 'y' to continue. Any other input will cancel the pipeline.[/bold green]")
                        if user_input.lower() == 'y':
                            self.console.print("[bold green]Pipeline finished. No incremental mode.[/bold green]")
                            self.Current_state = State.DOCUMENT_PIPELINE
                            self.Is_incremental = False
                        else:
                            self.console.print("[bold red]Pipeline cancelled by user.[/bold red]")
                            sys.exit()
                        
                    else: # No new addition or path failure
                        self.console.print("[bold green]Pipeline finished. No incremental mode.[/bold green]")
                        self.store_state()
                        self.config.whole_time()
                        return

                self.config.console.print(f"[bold green]Processing {self.Current_state.value} pipeline...[/bold green]")
                await self.state_pipeline_map[self.Current_state](self.config).main()
                self.config.console.print(f"[bold green]Processing {self.Current_state.value} pipeline finished.[/bold green]")
        
        except Exception as e:
            error_message = str(e)
            if 'Error cached' in error_message:
                self.Error_type = State.ERROR_CACHE
            elif 'error log' in error_message:
                self.Error_type = State.ERROR_LOG
            else:
                self.Error_type = State.ERROR
            self.store_state()
            raise Exception(f'Error happened in {self.Current_state.value}: {e}')
        except KeyboardInterrupt:
            self.store_state()
            self.config.console.print("\n[bold red]Pipeline interrupted by user.[/bold red]")
            sys.exit(0)
        
    def load_state(self):
        
        if os.path.exists(self.config.state_path):
            state_dict = json.load(open(self.config.state_path,'r')) # Download the contents of the "state.json" file to obtain the historical status of the workflow.
            self.Current_state = State(state_dict['Current_state'])
            self.Error_type = State(state_dict['Error_type'])
            self.Is_incremental = state_dict['Is_incremental']
        
    
    def store_state(self):
        
        json.dump(self.state_dict,open(self.config.state_path,'w')) # 写入状态字典
    
   
        
    def display_state_tree(self):
        
        tree = Tree("[bold cyan]🌳 State Tree[/bold cyan]")
        
        for state in self.state_sequence: # Add all the states present in the state list to the tree.
            tree.add(f"{state.value}", style="bright_green")
        
        self.console.print(tree)
        self.console.print(f"[bold green]Current working directory: {self.config.main_folder}[/bold green]")

        while True:
            # import sys, io
            # sys.stdin = io.StringIO('y\n')  # Pre-emptively insert "y\n" into stdin
            user_input = self.console.input("[bold blue]\nDo you want to start the pipeline? (y/n)[/bold blue] ")
            if user_input.lower() == 'y':
                self.console.clear()
                break
            elif user_input.lower() == 'n':
                self.console.print("[bold red]Pipeline cancelled by user.[/bold red]")
                sys.exit()
            else:
                self.console.input("[bold red]Invalid input. Please enter 'y' or 'n'.[/bold red]")
                
    def update_state_tree(self):
        
        self.console.clear()
        tree = Tree("[bold cyan]🚀 Processing Pipeline[/bold cyan]")
        index = self.state_sequence.index(self.Current_state)
        
        for i in range(index+1):
            tree.add(f"[green]{self.state_sequence[i].value} Done[/green]")
        
        self.console.print(tree)
    
    async def error_handler(self):
        
        self.update_state_tree() # Update the tree, current status and previous steps' pipeline to "done"
        
        if self.Error_type == State.ERROR_LOG or self.Error_type == State.ERROR:
            self.console.print("[bold red]Error logged. Rerun the pipeline from the current state.[/bold red]")
        
            try:
                await self.state_pipeline_map[self.Current_state](self.config).main()
        
            except Exception as e:
                self.store_state()
                self.Error_type = State.ERROR
                raise f'Error happened in {self.Current_state} pipeline, please check the error log.{e}'
           
        if self.Error_type == State.ERROR_CACHE:
        
            self.console.print("[bold red]Error cached. Rerun the pipeline from the current state.[/bold red]")
        
            try:
                # Restart
                # The "rerun" function is only available in the steps that involve using the large model.
                # Its purpose is to re-operate with the large model using the files saved after the model encountered an error.
                await self.state_pipeline_map[self.Current_state](self.config).rerun()
        
            except Exception as e:
                self.Error_type = State.ERROR_CACHE
                self.store_state()
                raise f'Error happened in {self.Current_state} pipeline, please check the error log.{e}'
        
        self.Error_type = State.NO_ERROR
       
    async def _run_async(self):
        
        self.load_state()
        
        self.Is_incremental = await INIT_pipeline(self.config).main()
            
        if self.Current_state == State.INIT:
            self.display_state_tree()
        
        if self.Error_type != State.NO_ERROR:
            await self.error_handler()
        
        if self.Error_type == State.NO_ERROR:
            await self.state_transition()  
    
    def run(self):
        asyncio.run(self._run_async())
        
        
