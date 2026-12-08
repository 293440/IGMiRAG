class Retrieval:

    def __init__(self, search_list:list = None):
        # --------------------------------------------------------------------------------------------------------------
        if search_list is None:
            search_list = []
        self.K = 60
        # --------------------------------------------------------------------------------------------------------------
        self._global_HNSW_results = None
        self.global_HNSW_results_with_distance = None
        self.global_id_to_distance = None  # storage {id: distance}
        self._global_id_to_hnsw_RRF = None # storage {id: RRF}
        # --------------------------------------------------------------------------------------------------------------
        self._local_HNSW_results = None
        self.local_HNSW_results_with_distance = None
        self.local_id_to_distance = None  # storage {id: distance}
        self._local_id_to_hnsw_RRF = None # storage {id: RRF}
        # --------------------------------------------------------------------------------------------------------------
        self._accurate_results = None
        self.accurate_results_with_proportion = None  # id_list (N L H)
        self.id_to_acc_proportion = None
        self._id_to_acc_RRF = None
        # --------------------------------------------------------------------------------------------------------------
        self.search_list = search_list if search_list is not None else []  # The list of IDs for the final search results
        self.unique_search_list = set()  # The set of IDs of the final search results
        # --------------------------------------------------------------------------------------------------------------

    def calculate_RRF(self, id_rank_list:list[str], id_to_score:dict[str,float]):
        """
        Calculate the Reciprocal Rank Fusion (RRF) score.

        Args:
            K (int): Smoothing constant, default value is 60.

        Returns:
            dict: {id: RRF score}
        """
        id_to_RRF = {}
        pre_id = None
        for rank, id in enumerate(id_rank_list, start=1):
            if pre_id is not None:
                if id_to_score[id] == id_to_score[pre_id]:
                    id_to_RRF[id] = id_to_RRF[pre_id]
                    pre_id = id
                    continue
            id_to_RRF[id] = 1 / (self.K + rank)
            pre_id = id
        return id_to_RRF

    @property
    def global_HNSW_results(self):
        if self._global_HNSW_results is None:
            self._global_HNSW_results = [id for _, id in self.global_HNSW_results_with_distance]
            self.global_id_to_distance = {id: distance for distance, id in self.global_HNSW_results_with_distance}
        return self._global_HNSW_results

    @property
    def local_HNSW_results(self):
        if self._local_HNSW_results is None:
            self._local_HNSW_results = [id for _, id in self.local_HNSW_results_with_distance]
            self.local_id_to_distance = {id: distance for distance, id in self.local_HNSW_results_with_distance}
        return self._local_HNSW_results

    @property
    def accurate_results(self):
        if self._accurate_results is None:
            self._accurate_results = [id for id, proportion in self.accurate_results_with_proportion]
            self.id_to_acc_proportion = {id: proportion for id, proportion in self.accurate_results_with_proportion}
        return self._accurate_results

    @property
    def global_id_to_hnsw_RRF(self):
        if self._global_id_to_hnsw_RRF is None:
            self._global_id_to_hnsw_RRF = self.calculate_RRF(self.global_HNSW_results, self.global_id_to_distance)
        return self._global_id_to_hnsw_RRF

    @property
    def local_id_to_hnsw_RRF(self):
        if self._local_id_to_hnsw_RRF is None:
            local_set = set(self.local_HNSW_results)
            cross_id = [gid for gid in self.global_HNSW_results if gid in local_set]
            if cross_id != []:
                rank = self.global_HNSW_results.index(cross_id[-1]) + 2
                index = self.local_HNSW_results.index(cross_id[-1]) + 1
                self._local_id_to_hnsw_RRF = {}
                if index >= len(self.local_HNSW_results):
                    return self._local_id_to_hnsw_RRF
                for id in self.local_HNSW_results[index:]:
                    self._local_id_to_hnsw_RRF[id] = 1 / (self.K + rank)
                    rank += 1
            else:
                self._local_id_to_hnsw_RRF = self.calculate_RRF(self.local_HNSW_results, self.local_id_to_distance)
        return self._local_id_to_hnsw_RRF

    @property
    def id_to_acc_RRF(self):
        if self._id_to_acc_RRF is None:
            self._id_to_acc_RRF = self.calculate_RRF(self.accurate_results, self.id_to_acc_proportion)
        return self._id_to_acc_RRF