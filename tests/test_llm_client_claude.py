"""Fin de génération Claude : une réponse coupée ou refusée n'est pas une réponse.

Sur l'interface de compatibilité OpenAI d'Anthropic, une coupure par la limite
de jetons ou un refus arrive sans exception : ``ask`` doit alors renvoyer son
message d'erreur habituel au lieu du texte partiel.
"""

from unittest.mock import MagicMock, patch

from core.llm_client import LLMClient

ERREUR = "Erreur : Impossible de joindre le moteur IA."


def _reponse(contenu, finish_reason, refusal=None):
    reponse = MagicMock(content=contenu)
    reponse.response_metadata = {"finish_reason": finish_reason}
    reponse.additional_kwargs = {"refusal": refusal} if refusal else {}
    return reponse


def _client(provider, reponse):
    with patch("core.llm_client.ChatOpenAI") as mock_chat_cls:
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = reponse
        mock_chat_cls.return_value = mock_llm
        return LLMClient(provider=provider, api_key="test-key")


class TestFinDeGenerationClaude:
    def test_reponse_complete_retournee(self):
        client = _client("Anthropic (Claude)", _reponse("Voix grave", "stop"))
        assert client.ask("s", "u") == "Voix grave"

    def test_reponse_coupee_devient_erreur(self):
        client = _client("Anthropic (Claude)", _reponse("Voix gra", "length"))
        assert client.ask("s", "u") == ERREUR

    def test_refus_devient_erreur(self):
        client = _client(
            "Anthropic (Claude)", _reponse("", "stop", refusal="Refus du modèle")
        )
        assert client.ask("s", "u") == ERREUR

    def test_reponse_vide_complete_reste_valide(self):
        """Le classifieur peut légitimement répondre par une ligne vide."""
        client = _client("Anthropic (Claude)", _reponse("", "stop"))
        assert client.ask("s", "u") == ""

    def test_autres_fournisseurs_inchanges(self):
        client = _client("Albert Large 120B", _reponse("texte", "length"))
        assert client.ask("s", "u") == "texte"
