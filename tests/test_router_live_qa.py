"""Requests the first live QA run on real weights sent to the wrong specialist (lexical router), as reported by the
Mac session; wording here is ours, not the battery's, so these check the vocabulary rather than memorise items."""

import pytest

from spike.orchestrator.router import LexicalRouter
from spike.specialists.catalog import load_catalog

ROUTER = LexicalRouter(load_catalog())


@pytest.mark.parametrize(("text", "want"), [
    ("¿Cuánto plazo tengo para ejercer el derecho de desistimiento de una compra online?", "law"),
    ("What is the cooling-off period for online purchases in the EU?", "law"),
    ("¿Por qué el cielo es azul?", "science"),
    ("How many moles are in 36 g of water?", "science"),
    ("Explica la diferencia entre precisión y recall en un clasificador.", "data"),
    ("Draw a confusion matrix for this classifier and compute the F1 score.", "data"),
    ("Escribe un microrrelato sobre un faro abandonado.", "writing"),
])
def test_live_qa_misroutes_now_reach_their_specialist(text, want):
    assert ROUTER.route(text).specialists == [want]


def test_recall_alone_is_not_a_data_question():
    assert ROUTER.route("Necesito recall de lo que hablamos ayer").specialists == ["core"]
