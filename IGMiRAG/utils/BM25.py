import math
from collections import Counter

class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.docs = docs
        self.k1 = k1
        self.b = b
        self.b = 0.15
        self.doc_len = [len(doc) for doc in docs]
        self.avgdl = sum(self.doc_len) / len(docs)
        self.doc_freqs = []
        self.idf = {}
        self.initialize()

    def initialize(self):
        df = {}
        for doc in self.docs:

            self.doc_freqs.append(Counter(doc))

            for word in set(doc):
                df[word] = df.get(word, 0) + 1

        for word, freq in df.items():
            self.idf[word] = math.log((len(self.docs) - freq + 0.5) / (freq + 0.5) + 1)

    def score(self, doc, query):
        score = 0.0
        common_elements = set(query) & set(self.doc_freqs[doc])
        count = len(common_elements)
        if (count == 1) == (self.doc_len[doc] == 1):
            for word in common_elements:
                freq = self.doc_freqs[doc][word]
                score += (self.idf[word] * freq * (self.k1 + 1)) / (
                            freq + self.k1 * (1 - self.b + self.b * self.doc_len[doc] / self.avgdl))
        return score