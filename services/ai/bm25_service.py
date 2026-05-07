import re
import math
from typing import List, Dict, Any, Optional, Tuple
from collections import Counter


class BM25Service:
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.corpus_size = 0
        self.avgdl = 0
        self.doc_freqs = {}
        self.idf = {}
        self.doc_len = []
        self.corpus = []

    def fit(self, corpus: List[str]):
        self.corpus = corpus
        self.corpus_size = len(corpus)
        nd = {}
        for document in corpus:
            self.doc_len.append(len(document))
            features = self._tokenize(document)
            for feature in features:
                nd.setdefault(feature, 0)
                nd[feature] += 1

        for feature, freq in nd.items():
            df = freq
            self.doc_freqs[feature] = df

        total_docs_len = sum(self.doc_len)
        self.avgdl = total_docs_len / self.corpus_size if self.corpus_size > 0 else 0

        for feature, freq in self.doc_freqs.items():
            idf = math.log((self.corpus_size - freq + 0.5) / (freq + 0.5) + 1)
            self.idf[feature] = idf

    def _tokenize(self, text: str) -> List[str]:
        text = re.sub(r'[^\w\s\u4e00-\u9fff]', ' ', text.lower())
        tokens = text.split()
        return tokens

    def get_sparse_vector(self, text: str) -> Dict[int, float]:
        if not self.corpus:
            return {}

        scores = self.get_scores(text)
        sparse_vector = {}
        for idx, score in enumerate(scores):
            if score > 0:
                sparse_vector[idx] = score
        return sparse_vector

    def get_scores(self, query: str) -> List[float]:
        query_features = self._tokenize(query)
        scores = []

        for i in range(self.corpus_size):
            score = self._score(query_features, i)
            scores.append(score)

        return scores

    def _score(self, query_features: List[str], doc_idx: int) -> float:
        doc_len = self.doc_len[doc_idx]
        doc_features = self._tokenize(self.corpus[doc_idx])

        score = 0.0
        for feature in query_features:
            if feature not in self.doc_freqs:
                continue

            freq = doc_features.count(feature)
            df = self.doc_freqs[feature]
            idf = self.idf[feature]

            term_freq = (freq * (self.k1 + 1)) / (freq + self.k1 * (1 - self.b + self.b * doc_len / self.avgdl))
            score += idf * term_freq

        return score

    def get_top_k_indices(self, text: str, k: int = 10) -> List[Tuple[int, float]]:
        scores = self.get_scores(text)
        indexed_scores = list(enumerate(scores))
        sorted_scores = sorted(indexed_scores, key=lambda x: x[1], reverse=True)
        return sorted_scores[:k]


class SparseVectorGenerator:
    def __init__(self):
        self.bm25_service = BM25Service()

    def generate_sparse_vector(self, text: str, documents: List[str]) -> Dict[int, float]:
        self.bm25_service.fit(documents)
        return self.bm25_service.get_sparse_vector(text)

    def generate_batch_sparse_vectors(
        self,
        texts: List[str],
        documents: List[str]
    ) -> List[Dict[int, float]]:
        self.bm25_service.fit(documents)
        return [self.bm25_service.get_sparse_vector(text) for text in texts]

    def compute_bm25_scores(
        self,
        query: str,
        documents: List[str],
        top_k: int = 10
    ) -> List[Tuple[int, float]]:
        self.bm25_service.fit(documents)
        return self.bm25_service.get_top_k_indices(query, top_k)


def text_to_sparse_vector(text: str, documents: List[str]) -> Dict[int, float]:
    generator = SparseVectorGenerator()
    return generator.generate_sparse_vector(text, documents)


def batch_texts_to_sparse_vectors(
    texts: List[str],
    documents: List[str]
) -> List[Dict[int, float]]:
    generator = SparseVectorGenerator()
    return generator.generate_batch_sparse_vectors(texts, documents)