"""MMR selection and vector retrieval."""

from app.services.chunker import Chunk
from app.services.retriever import Retriever, mmr_select
from app.services.vector_store import VectorStore
from tests.fakes import FakeEmbedder


def test_mmr_prefers_diverse_results_over_near_duplicates():
    query = [1.0, 0.0]
    candidates = [
        [1.0, 0.0],  # best match
        [0.99, 0.14],  # near-duplicate of the best match
        [0.0, 1.0],  # off-topic but different
    ]
    picked = mmr_select(query, candidates, k=2, lambda_mult=0.3)

    assert picked == [0, 2]


def test_mmr_returns_top_relevance_when_lambda_is_one():
    query = [1.0, 0.0]
    candidates = [[0.0, 1.0], [1.0, 0.0], [0.5, 0.5]]

    assert mmr_select(query, candidates, k=2, lambda_mult=1.0) == [1, 2]


def test_mmr_handles_empty_input_and_zero_k():
    assert mmr_select([1.0], [], k=3) == []
    assert mmr_select([1.0], [[1.0]], k=0) == []


def test_retriever_returns_top_k_from_the_right_document(tmp_path):
    embedder = FakeEmbedder()
    store = VectorStore(tmp_path / "chroma")
    chunks = [
        Chunk("p1-c0", "doc-a", 1, 0, "the refund policy allows returns within thirty days"),
        Chunk("p2-c0", "doc-a", 2, 0, "shipping takes five business days to arrive"),
        Chunk("p3-c0", "doc-a", 3, 0, "warranty covers manufacturing defects for one year"),
    ]
    store.replace_chunks("doc-a", chunks, embedder.embed_documents([c.text for c in chunks]))
    store.replace_chunks("doc-b", chunks[:1], embedder.embed_documents([chunks[0].text]))

    retriever = Retriever(embedder, store, top_k=2, candidates=3, mmr_lambda=0.6)
    results = retriever.retrieve("doc-a", "what is the refund policy for returns")

    assert len(results) == 2
    assert results[0].chunk_id == "p1-c0"
    assert {r.chunk_id for r in results} <= {"p1-c0", "p2-c0", "p3-c0"}
    assert all(r.page in {1, 2, 3} for r in results)


def test_retriever_returns_nothing_for_unknown_document(tmp_path):
    store = VectorStore(tmp_path / "chroma")
    retriever = Retriever(FakeEmbedder(), store, top_k=6, candidates=20)

    assert retriever.retrieve("missing", "anything") == []
