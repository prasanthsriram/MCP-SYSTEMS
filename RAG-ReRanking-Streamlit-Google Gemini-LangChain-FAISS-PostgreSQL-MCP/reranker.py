
from functools import lru_cache

from FlagEmbedding import FlagReranker


MODEL_NAME = "BAAI/bge-reranker-v2-m3"


@lru_cache(maxsize=1)
def get_reranker():
    """
    Load the reranker once and reuse it.

    CPU configuration:
    use_fp16=False is safer for CPU inference.
    """

    return FlagReranker(
        MODEL_NAME,
        use_fp16=False,
        query_max_length=256,
        passage_max_length=512
    )


def rerank_documents(
    question,
    documents,
    top_n=5
):
    """
    Re-rank retrieved LangChain Documents.

    Args:
        question: User's question.
        documents: Documents returned by FAISS.
        top_n: Number of documents to keep.

    Returns:
        Documents sorted by reranker relevance score.
    """

    if not documents:
        return []

    reranker = get_reranker()

    pairs = [
        [
            question,
            document.page_content
        ]
        for document in documents
    ]

    scores = reranker.compute_score(pairs)

    # Ensure scores are iterable for a single candidate too.
    if not isinstance(scores, list):
        scores = [scores]

    scored_documents = list(
        zip(documents, scores)
    )

    scored_documents.sort(
        key=lambda item: float(item[1]),
        reverse=True
    )

    return [
        document
        for document, score in scored_documents[:top_n]
    ]
