from dataclasses import dataclass
from enum import Enum
from typing import Literal

class ModeEnum(str, Enum):
    SEARCH = "search"
    ANSWER = "answer"

class QueryOptimizeEnum(str, Enum):
    NO_OPTIMIZE = "no_optimize"
    RECORD = "record" # Store query records

@dataclass
class EvalParam:
    dataset: Literal["popqa","musique", "hotpotqa", "2wikimultihopqa", "mix", "pathology"] = "2wikimultihopqa"
    type: Literal["AIGC","qa"] = "qa"
    metric:list[str] | str = None # ['EM', 'F1', 'Acc']
    def __post_init__(self):
        if self.metric is None:
            self.metric = ['EM', 'F1']

@dataclass
class PathParam:
    save_path: str = None  # Default is None. The storage directory for the query records.
    load_path: str = None  # The knowledge base directory has been activated. If "None" is selected, it defaults to the initial knowledge base.

@dataclass
class QueryParam:
    mode: Literal["search", "answer", "naive"] = "search"
    is_eval: bool = False   # If it is in the eval mode, then enable the 4qa mode.
    opt_mode: QueryOptimizeEnum = QueryOptimizeEnum.NO_OPTIMIZE
    query_name: str = 'test_v0'  # Default as the storage directory
    eval_param: EvalParam = EvalParam()
    path_param: PathParam = PathParam()