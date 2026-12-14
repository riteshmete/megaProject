from app.schemas import RelatedLaw
from app.services.laws import LAWS, MAX_LAWS, keep_known_laws, laws_for_ai


def test_every_law_links_to_india_code():
    for law_id, (name, about, url) in LAWS.items():
        assert url.startswith("https://indiacode.gov.in/act/"), law_id
        assert name.startswith("The "), law_id


def test_the_ai_sees_every_law_id():
    text = laws_for_ai()
    for law_id in LAWS:
        assert law_id + ":" in text


def test_adds_the_official_name_and_link():
    [law] = keep_known_laws([RelatedLaw(law_id="contract_act", why="Penalty clause")])
    assert law.name == "The Indian Contract Act, 1872"
    assert law.url == LAWS["contract_act"][2]


def test_drops_made_up_laws():
    suggestions = [RelatedLaw(law_id="made_up_act"), RelatedLaw(law_id="stamp_act")]
    assert [law.law_id for law in keep_known_laws(suggestions)] == ["stamp_act"]


def test_ignores_a_link_from_the_ai():
    # Even if the AI sends its own link, we replace it with the checked one
    [law] = keep_known_laws([RelatedLaw(law_id="stamp_act", url="https://example.com/fake")])
    assert law.url == LAWS["stamp_act"][2]


def test_keeps_at_most_six():
    suggestions = [RelatedLaw(law_id=law_id) for law_id in LAWS]
    assert len(keep_known_laws(suggestions)) == MAX_LAWS
